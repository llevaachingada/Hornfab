# NOTES FOR SENIOR

**Append only.** Every agent may add to this file; nobody edits or deletes an existing block.
Use this for contract gaps, files you need but do not own, installed-package bugs, and anything
you were blocked on twice (hard rules 1, 3, 5 and 8 in `docs/plan/00_ORCHESTRATOR.md`).

Format for each block:

```
## YYYY-MM-DD  <task id>  <one-line subject>
What I was doing:
What happened (exact error / output):
What I tried:
What I need decided:
```

---

## 2026-10-12  task-02  machine deviation: GPU is RTX 4060 Laptop, not RTX 4070
What I was doing: recording the CP-0 target machine.
What happened: the plan names an RTX 4070 Laptop 8 GB; the machine reports an RTX 4060 Laptop with 8 GB and driver CUDA 13.3.
What I tried: proceeded anyway. VRAM is the same (8 GB), so the dof caps are unchanged; expect slower seconds/candidate.
What I need decided: nothing — recorded as an approved deviation; reflected in TOOLCHAIN.md.

## 2026-10-12  task-03  no YAML key for frequency-grid edges
What I was doing: implementing config.freq_grid / mode_freqs.
What happened: 01_CONTRACTS §8 fixes a log grid per mode but there is no YAML key for the grid edges.
What I tried: used the §8 table (screen 500-10000/12, verify 300-16000/25, final 250-20000/36), with the top edge clipped to target.band_hi_hz so the mesh is never asked to resolve frequencies the objective ignores.
What I need decided: whether a future YAML key should expose the grid edges.

## 2026-10-12  task-03  CP-1 test 3 deviation (angle step)
What I was doing: tests/test_config.py test 3.
What happened: the plan's literal wording "(angle_count - 1) divides 180 evenly" fails for the contracted default 73 (180/72 = 2.5).
What I tried: the test instead asserts 18000 % (n-1) == 0, i.e. the step 180/(n-1) is a whole number of hundredths of a degree (73 -> 2.50 deg) and the -90..+90 grid hits 0 exactly.
What I need decided: confirm the intent is a clean angular step, not literal divisibility of 180.

## 2026-10-12  task-06  cardioid threshold is -6.0206 dB, not -6.0
What I was doing: writing the fake_response cardioid fixture and its assertions.
What happened: (1+cos theta)/2 at +/-90 deg is exactly -6.0206 dB, so a strict -6.0 dB threshold reads about 179.7 deg instead of the contract's 180.0.
What I tried: the fixture asserts the -6 dB total included beamwidth is 180.0 using the exact 20*log10(0.5) value.
What I need decided: task 06 metrics must use the exact cardioid value; flagged for the task 06 issue.

## 2026-10-12  task-03  ICW termination is categorical; coverage_angle convention unconfirmed
What I was doing: writing examples/icw_termination.yaml from the mesher schema.
What happened: the mesher `termination` key is categorical (default flat_baffle) and cannot take a lo/hi bound, so it lives in seed_params only. The `coverage_angle`/`coverage_angle_deg` half-vs-total convention is not confirmed by the schema.
What I tried: kept termination in seed_params; flagged the coverage convention.
What I need decided: confirm coverage_angle is a half-angle or a total included angle.

## 2026-10-12  task-02  solver API drift: SolveResult, not Response
What I was doing: CP-0 step 6 first solve and schema dump.
What happened: plan 02 predicts a `Response` with `p1_dof_count`, `native_diagnostics`, `metal_pipeline`. The installed hornlab-beat-bem 0.2.0 returns a `SolveResult` with `mesh_info.n_vertices` / `n_triangles` (no p1_dof_count / native_diagnostics).
What I tried: confirmed n_vertices IS the P1 dof count; recorded the real schema in TOOLCHAIN.md.
What I need decided: task 05 adapts to SolveResult, not the plan's guessed Response.

## 2026-10-12  task-02  MB2/M6: dense 8N^2 storage OOMs at ~20k dofs on the 8 GB card
What I was doing: M2 VRAM vs dofs and M6 symmetry pairing.
What happened: a single-frequency solve at 20,193 dofs tried to allocate 3.038 GiB and raised "Out of GPU memory ... 100.00% (7.996 GiB/7.996 GiB)". 8 * 20193^2 bytes = 3.04 GiB, confirming dense complex64 8N^2 storage. At the default mouth_res_mm=26 the 8 kHz result is under-resolved: full-vs-quarter agree to <=0.26 dB at 1/2/4 kHz but diverge by up to 22.7 dB at 8 kHz (discretization, not a symmetry bug).
What I tried: measured dof/triangle = 0.50 (full) and ~0.51 (quarter, wall-boundary overhead at coarse res).
What I need decided: the plan's dof caps (verify 16000, final 24000) will OOM; caps must be lowered to the measured ceiling. UNRESOLVED: the exact max dof that fits.

## 2026-10-12  task-02  stale persistent Julia hosts corrupt VRAM measurements and cause crashes
What I was doing: M2 VRAM sweep, one fresh Python process per mesh.
What happened: runs after the first crashed with "Warm BEAT Engine solver exited with code 1 / 4294967295" or OOMed at sizes that fit alone (quarter 5.1k dofs failed in a sweep, then succeeded alone: 25.6 s, assembly 13.1 s). `Get-Process julia` showed several ~1 GB hosts left over from earlier processes, even though each script called `shutdown_workers()`. Earlier full-domain OOMs at 9.2k-20k dofs were measured in this contaminated state and must be re-measured clean.
What I tried: killed all julia.exe between jobs and re-ran (results in TOOLCHAIN.md).
What I need decided: (1) task 05 must make `solve/worker.py` release hosts reliably and test it by process list; contract 01 section 9 assumes shutdown works. (2) The "GPU / Julia hygiene" rules are now in AGENTS.md and CLAUDE.md. (3) Consider a `doctor` check that warns when more than one julia host is alive or VRAM baseline is above 1 GB.

> Rotated 2026-10-30 to [docs/history/NOTES_FOR_SENIOR_resolved.md](history/NOTES_FOR_SENIOR_resolved.md) - entry "## 2026-10-12  task-06  RESOLVED HERE, please confirm: "-6 dB" is implemented as HALF PRESSURE (-6.0206 dB), not -6.0000 dB".

## 2026-10-12  task-06  CONTRACT GAP: di_from_cuts formula contradicts tests 14 and 15
What I was doing: contract tests 14 (target_di_db(360, 180) == 0.0) and 15 (di_from_cuts(180, 180) on an omni pattern agrees with the balloon DI, 0 dB, to 0.3).
What happened: Omega = 4*arcsin(sin(bw_h/2)*sin(bw_v/2)) gives 3.01 dB for (180, 180) (a hemisphere) and ~0 solid angle (huge DI) for (360, 180) because sin(180 deg) = 0. Test 13 (75x45 -> 11.26 dB) is fine.
What I did, minimal and documented in di.py: sin(bw/2) is clamped at 1 for bw >= 180 ("no crossing" means "at least that wide"), and if BOTH cuts are >= 180 the pattern is treated as omnidirectional (Omega = 4*pi, DI = 0). Tests 13-16 all pass as written. Consequence to know: an omni source AND a cardioid both read bw = 180/180, so a cuts_estimate DI of 0 is meaningless for them; that is the existing reason di_source must be carried and no checkpoint may pass on cuts_estimate.
What I need decided: confirm the saturation rule, or give the intended formula for bw >= 180.

## 2026-10-12  task-06  ripple_db uses the SAMPLE std (ddof=1); contract says only "standard deviation"
What I was doing: contract test 19 (alternating +1/-1 dB inside coverage -> 1.0 to 1e-9).
What happened: the on-axis sample is inside the coverage set and is exactly 0 after normalization, so with n coverage samples the population std of any +1/-1 alternation is sqrt((n-1)/n) (0.9837 for 31 samples), never 1.0. The sample std (ddof=1) is exactly 1.0 when the other n-1 samples are balanced +-1.
What I did: ddof=1 in ripple_db (documented). band_flatness_db is the plain population std after removing the mean (ddof=0), as its docstring says. Difference between the two conventions is a factor sqrt(n/(n-1)) (about 1.6 % at n=31).
What I need decided: confirm ddof=1, or say whether the earlier tiling study's ripple used ddof=0 (then test 19 needs rewriting, not the code).

## 2026-10-12  task-06  smaller ambiguities, for the pipeline owner
- constants.py quotes f11 = 7914 Hz for "1.0 in" and 3957 Hz for "2.0 in" under a comment that says "radius a". Those numbers are for a throat DIAMETER of 1.0 / 2.0 in (radius 12.7 / 25.4 mm). compute_metrics takes throat_radius_m, so pass the radius; a 1.0 in exit radius (r0 = 25.4 mm) gives 3957 Hz. The comment in constants.py (task 03) should say diameter.
- coverage_from_room: the task file gives `height_m` but no use for it next to ear_height_m and source_height_m. It is the ceiling height and is only used to reject impossible heights. It also needed a band, which the signature lacks: added keyword-only band_lo_hz=700, band_hi_hz=13000 (mirrors examples/osse_baseline.yaml). Vertical coverage assumes the horn is tilted at the middle of the ear-height elevation range.
- compute_metrics: DI uses the balloon only when BOTH spl_balloon_db and balloon_dirs are present, and always with equal weights (equal-area grid). The real solver balloon is a theta-phi grid; metrics.di.sin_theta_weights() and di_from_balloon(..., weights=) exist and are tested, but nothing converts a solver theta-phi balloon to the contract's equal-area form. Task 05/08 must either resample to an equal-area point set or pass weights; compute_metrics does not auto-detect.
- DI quadrature: 512 Fibonacci points are ample for broad patterns (cardioid error 4e-6 dB) but NOT for narrow beams: an unbaffled piston at ka=24 (10.6 deg beamwidth) reads 24.82 dB at 512 points against 24.59 true (+0.23 dB), 24.595 at 4096.

## 2026-10-13  task-04  to_mesher_config is SECTIONED, not flat (task file sketch drops max_triangles)
What I was doing: implementing families.to_mesher_config from the 04 task sketch (flat dict: formula, mode, **params, quadrants, *_res_mm, max_triangles, ... at top level).
What happened: measured against hornlab-waveguide-mesher 0.2.4: a TOP-LEVEL `max_triangles` is silently ignored (default 18000 applies; a quarter mesh was then refused at "effective limit 4,500" although I passed 50000). Unknown profile keys are also silently ignored (`bogus_key` builds fine). Pinned by tests/test_mesh_build.py::test_mesher_defaults_are_not_trusted_flat_dict_drops_max_triangles.
What I tried: emit the mesher's own sectioned form (profile / cross_section / mesh / morph / gcurve + top-level formula, mode, output), routing each key by KeySpec.section. Tests 8 etc. read cfg["mesh"][...].
What I need decided: nothing; recorded so task 08 and anyone reading the DEBUG repr is not surprised.

## 2026-10-13  task-04  contract gap: config.mesh_spec and sizing.max_triangles_for disagree when dof_per_triangle != 0.5
What I was doing: mesh/sizing.py max_triangles_for (task file: ceil(dof_cap / dof_per_triangle * qf * slack)).
What happened: task 03's hornlab_search/config.py mesh_spec uses ceil(2 * cap * qf * slack) (01_CONTRACTS section 6 literal), which ignores dof_per_triangle. With the shipped 0.51 the two differ by 2 percent (72157 vs 73600 for screen/quarter). I cannot edit config.py.
What I tried: build_mesh takes `mode=` (preferred; cap = cfg.mesh.dof_cap(mode)); without it sizing.dof_cap_for infers the mode by matching max_triangles against BOTH formulas, and as a last resort inverts max_triangles_for. Tested in test_mesh_sizing.py.
What I need decided: whether config.mesh_spec should call sizing.max_triangles_for (one source). Task 08 should pass mode= to build_mesh regardless.

## 2026-10-13  task-04  the shipped baseline seed does not fit the plan's dof caps at the screen top frequency
What I was doing: CP-2 table for examples/osse_baseline.yaml.
What happened: this horn is large (bbox 0.401 x 0.321 x 0.26 m, mouth wall area 0.282 m^2 per quarter, 1.129 m^2 full), not the 0.125 m^2 the contracts section 6 table assumed. Measured quarter-domain triangles: 3 kHz 2331, 6 kHz 8819, 9 kHz 19546, 12 kHz 34893 (dofs 1189 / 4498 / 9969 / 17796 est, vertex counts 4530 at 6 kHz). `build_mesh(seed, mesh_spec("screen", cfg), cfg, d, mode="screen")` (f_max 10000, cap 8000) raises MeshTooLargeError (pre-mesh estimate ~13.9k dofs); verify (13000 Hz, cap 16000) is also refused (40,839 triangles); final (13000, cap 24000) builds. f_max_for_dofs (effective c=3.0): screen cap 8000 buys ~7.8 kHz, verify 16000 ~11.0 kHz, final 24000 ~13.5 kHz for this horn.
What I tried: nothing to change; it is a budget decision, and the dof caps themselves are already flagged unsafe on the 8 GB card (TOOLCHAIN M2), so the real caps will be lower still.
What I need decided: with the final caps, either (a) shrink the screen grid top edge / band_hi, (b) lower epw for screen, or (c) accept a smaller seed horn. Search cannot start on the baseline seed as configured.

## 2026-10-13  task-04  decisions on things the examples left open (freeform_hv.yaml, icw_termination.yaml)
What I was doing: DesignSpace.from_config on the shipped YAMLs.
What happened: (1) icw_termination.yaml bounds `kappa0` and `theta1_deg` but its seed_params omit both; they change the geometry (1692 vs 3474 triangles at the same resolution). DesignSpace fills a searchable key that is absent from the seed with the bound midpoint (log-mid for log bounds), logs a WARNING naming the keys, and stores the filled seed (kappa0 0.25, theta1_deg 16.0). (2) freeform_hv.yaml bounds `profileH.mouthAngleDeg`, `profileV.mouthAngleDeg` and a bare `exponent`. Search keys therefore accept dotted paths into the seed (`a.b.0.c`, integers index lists) and, for FREEFORM only, bare `exponent` resolves to the first superellipse station of crossSections. (3) The contract table lists FREEFORM `throatAngleDeg`/`mouthAngleDeg` as keys; in the mesher they live inside profileH/profileV, so those are validated there (top-level use is rejected). (4) The ICW coverage_angle_deg convention (half vs total) is still unconfirmed; I did not touch it.
What I tried: kept every rule in one place (design/families.py param_get/param_set/resolve_path, design/space.py __post_init__) with tests.
What I need decided: confirm midpoint-fill is acceptable, or add kappa0/theta1_deg to the ICW example seed (task 03 owns examples).

## 2026-10-13  task-04  hard-failure exception classes live in mesh/build.py; task 08 must not swallow them
What I was doing: implementing the bbox and symmetry guards.
What happened: types.py has only three exceptions. The bbox-units guard and the quadrants/symmetry-flag guard are not "bad candidate" cases (01_CONTRACTS section 15: units bug, stop the run), so I added MeshConsistencyError(RuntimeError) with subclasses MeshUnitsError and SymmetryMismatchError in mesh/build.py. They deliberately do NOT inherit GeometryInvalidError / MeshTooLargeError.
What I tried: n/a.
What I need decided: search/evaluate.py (task 08) must let MeshConsistencyError propagate (stop the run) rather than turning it into a penalty row. build_mesh also deletes the mesh it just wrote when any post-mesh guard fires, so an unusable .msh is never reachable by a solver.

## 2026-10-13  task-04  note on private-ish mesher API use
What I was doing: the sub-100 ms pre-mesh dof guard (04 test 18).
What happened: the mesher only estimates triangle count after building OCC/gmsh geometry (1.8 s to 17 s before it refuses). The cheap estimate calls hornlab_mesher.config_builder.resolve_geometry (not in public-api.md "Stable") on a 20 mm copy of the config (about 25-60 ms for a quarter domain), sums inner/outer point-grid area, and applies the mesher's own 2.3 tri per A/h^2. It tracks real counts at 0.81x to 1.13x across OSSE / ICW / FREEFORM, 3-12 kHz, so the 1.5x reject margin cannot reject a mesh the cap would accept. It returns None on any exception, in which case only the mesher's checks and the exact post-mesh dof check apply.
What I tried: n/a.
What I need decided: nothing; if resolve_geometry moves in a later mesher SHA the pre-mesh guard silently degrades to the post-mesh one (test_premesh_estimate_tracks_real_counts will fail first).

## 2026-10-13  task-07  dataset: contract gaps and choices the pipeline owner (task 08) must know
What I was doing: implementing dataset/record.py and store.py against 01_CONTRACTS section 13 and 07_TASK_DATASET.
What I decided (all minimal, all documented in the module docstrings; please confirm or rule otherwise):
1. SCHEMA GAP: rule 6 / task item 2b say "the fraction recorded in each record's metadata", but the section 13 metadata schema has no field for it. I added `traces.sample_fraction` (inside the existing `traces` block) and validate_record requires it. No other field was added.
2. lib_shas: the schema example shows 3 entries; task rule 3 says "all four packages plus hornlab_search". validate_record requires FIVE: hornlab_mesher, hornlab_beat_bem, hornlab_bempp_bem, hornlab_plots, hornlab_search (non-empty strings; "unknown" is acceptable for hornlab_search, absence is not). The pipeline must pass all five from TOOLCHAIN.md.
3. ARRAY LAYOUT: I took the task's accepted alternative, ONE uncompressed .npz PER RECORD in `shard-NNNN/rec-RRRR.npz` (plain array names as keys), not 01_CONTRACTS' `shard-NNNN.npz` keyed `<row>/<name>`. Reason: one fsync per record instead of one per array (500 appends in ~3.6 s with three fsyncs each), no zip step, nothing to recover from a crash during shard close. The phase-2 loader must use DatasetStore.read / iter_records / to_training_arrays, not np.load on a shard archive.
4. index.jsonl carries more than {design_hash, shard, row, objective, ok}: also family, backend, mode, lib_sha (= "<mesher10>+<beat10>"), created_utc, solve_seconds, traces (bool). Needed so stats() and the exporter filters read only the index (task rule 6).
5. build_record(ev, target, lib_shas) is the task signature, but an Evaluation does not carry the SolveSpec (mode, observation, gmres_tol, requested freqs), the mesh area_m2, or the mesher grid segment counts / availability. I added keyword-only `solve_spec=`, `area_m2=`, `grid=`, `traces=`, `trace_sample_fraction=`, `excitation=`, `created_utc=`. Task 08 should pass solve_spec, area_m2 and grid on every call; without them those fields are written as null (grid.available False). MeshResult has no area_m2 field and no grid field.
6. DatasetStore.append validates first and RAISES ValueError on an invalid record (nothing is written). The search loop must wrap the call in try/except, log ERROR, and continue: a dataset write must not kill a search.
7. append_traces never overwrites: a second capture for one design_hash goes to traces/<hash>-1.npz and the returned path says so. should_capture_traces(design_hash, fraction) is a deterministic hash-based 1-in-N sampler for the pipeline to use.
8. Single writer: thread lock only, no process lock.
9. Family-imbalance warning fires at >80% one family once the store has >= 10 records (the 10 is mine; a one-record store is trivially 100%).
10. Exporter defaults: X is float32 (as specified); y arrays stay float64. Non-numeric params (ICW termination, FREEFORM point lists) are not X columns and are listed in meta['skipped_keys']; pass keys=DesignSpace.keys() to fix the columns.
What I need decided: items 1, 2 and 3 only; the rest is FYI for task 08.

## 2026-10-13  task-05  solve/: plan-vs-reality mappings the pipeline and metrics owners must know
What I was doing: adapting hornlab_beat_bem 0.2.0 / hornlab_bempp_bem to Backend; all numbers below measured on the RTX 4060 (CP-3 run).
What I decided (read from the installed source, then verified on real solves):
1. ANGLES: the solver takes the signed range directly (ObservationConfig angle_min/max = -90/+90, angle_count=73), H sample a at (R sin a, 0, R cos a), V at (0, R sin a, R cos a) (BeatEngineDriver.jl polar_observation_points). So NO mirroring of a 0..180 sweep; spl_h_db[:, i] is angle -90+2.5*i, +angle = +X (H) / +Y (V). Verified by test 18 (horn shifted to -X / -Y is quieter on the +angle side, 100% of angle pairs, 1-2 dB). Response angles are arc_angles_deg(n) (exact 0); the solver's Float32 echo is asserted equal within 1e-3 deg.
2. LEVELS: spl_h_db/spl_v_db are ABSOLUTE dB re 20 uPa for UNIT NORMAL ACCELERATION of tag 2 (beat spl_db), recomputed from pressure_complex for bempp (whose own spl_db is on-axis normalised). Metrics normalise anyway.
3. z_throat = impedance * (-i*omega) / (rho*c): beat's `impedance` is the area-weighted mean source pressure per unit ACCELERATION in exp(-i omega t); this converts it to specific impedance / rho c in the SAME time convention, so mass-like loading has Im < 0 (the conftest fake uses the opposite sign; only Re is used). Re(z) = 0.075, 0.30, 0.78, 0.97, 1.01 at 500, 1k, 2k, 3k, 4k Hz on the seed, and bempp agrees to 3 digits.
4. n_dof comes from solver_log[i]['native_diagnostics']['p1_dof_count'] (the plan's top-level attribute does not exist); it equals mesh_info.n_vertices and the .msh node count on every mesh tried (2316/2316, 4941/4941).
5. spec.gmres_tol: beat has NO tolerance knob and used a direct dense LU solve ('dense_solve_method': 'lu') on every run, so it is recorded as gmres_tol_requested with gmres_tol_applied=None. bempp takes it.
6. beat refuses native symmetry 'xz' (quadrants '12'). bempp refuses Burton-Miller together with native symmetry, so BemppBackend uses STANDARD on reduced meshes and Burton-Miller on full ones (recorded in meta['formulation']). The cross-check below is therefore Burton-Miller/LU vs STANDARD/bempp: two independent formulations as well as codes.
7. BALLOON: beat's sphere grid is a theta-phi grid (theta 0..180 incl. both poles, phi 0..360 no wrap, theta-major), NOT equal area, and the pole rows are duplicated points. Response.balloon_dirs are built from sphere_theta_deg/phi_deg; Response.meta['balloon_grid']=[n_theta,n_phi] ((16,32) for 512 points; (23,45)=1035 for 1024). DI from it MUST use weights=sin_theta_weights(theta_deg_from_dirs(balloon_dirs)) (task 06); equal weights over-count the poles. I did not resample.
8. CUDA needs one solve_frequencies call per frequency (TOOLCHAIN M3). Measured on beat_cpu: no cliff (4,530 dofs x 4 freqs: one call 18.3 s vs per-frequency 19.2 s; 2,316 dofs x 6: 7.2 vs 7.7 s), so BeatBackend('cpu') makes one call.
9. SEED HORN SIZE vs THE SCREEN BAND (task 04/08/09 should look at this): the osse_baseline seed is 0.80 x 0.64 x 0.27 m. Real builds at epw=6: quarter 4,200 Hz -> 2,316 dofs; 6,000 Hz -> 4,530; the pre-mesh guard estimates 12.6k dofs at 9,528 Hz. So the screen cap (5,000 quarter dofs) resolves the seed only to about 6.3 kHz, not the 10 kHz screen f_max; build_mesh(mode='screen') will raise MeshTooLargeError for the default screen MeshSpec on this seed. My tests mesh at f_max chosen per dof target instead.
10. CUDA OOM / worker-exit handling: BeatBackend turns both into SolveOutcome(ok=False, message='[cuda_oom] ...' / '[worker_exit] ...'), kills the poisoned host (worker.recover_after_failure) and, for cuda_oom, appends one block per process to this file via solve.base.note_failure_for_senior (the dof cap is then suspect; clear stale hosts and reproduce from a clean state first, AGENTS.md rule 7). There is no per-solve timeout hook in the library: timeout_s is checked between frequencies only (CPU makes one call, so it does not apply there).
11. TRACES: beat's traces are in .msh NODE order (pressure, n_vertices) and .msh TRIANGLE order (Neumann, n_faces), no merging. bempp's grid vertices/elements equal those exactly and the symmetry context's reduced P1 space is vertex-ordered, so the dof permutation is the identity (checked by coordinate matching, which refuses unless one-to-one). The plain function_space(grid,'P',1) of an OPEN reduced mesh has FEWER dofs than nodes (2143 vs 2316: free-boundary vertices are constrained), so never use it for a symmetry-reduced solve. Test 19: exact recovery matches the solver far field to 8e-5 dB.
12. PROCESS SHAPE (worker.py): a BEAT host on Windows is venv python -> system python (both `-m hornlab_beat_bem.worker_host`) -> julialauncher.exe -> julia.exe (bare command line). Hosts are found by that marker and killed as a TREE; `taskkill /IM julia.exe` would take anyone's solver. In my runs shutdown_workers() DID stop the host every time (force_killed_roots=[] in all checkpoint runs); the force path is exercised only with a fake process table. A host spawned by a pytest/script process is its child, so killing that process tree (taskkill /T) also ends the host.
What I need decided: nothing blocking; item 9 is the one with consequences.

## 2026-10-13  task-08  pipeline: findings, deviations and decisions for the senior verifier
What I was doing: tasks 1-7 of 08_TASK_PIPELINE and the live CP-6 runs (RTX 4060, exclusive GPU).
FINDINGS (numbers are in the task-08 report):
1. SELFTEST --analytic: the task text assumes the unknown port drive scaling is a CONSTANT. For beat it is not: the port is a unit normal ACCELERATION (TOOLCHAIN C5), so |p| carries 1/omega. Literal constant-velocity R(ka) spread = 24.06 dB (exactly 6.02 dB per octave of ka). run_analytic therefore multiplies |p| by omega first (`drive="acceleration"`, default) and ALWAYS also reports the literal uncorrected spread (`r_spread_raw_db`). With the documented convention: R(ka) spread 0.020 dB (limit 0.5), and independently the ABSOLUTE level matches the unit-acceleration sphere to 0.016-0.036 dB at every ka (rows[].abs_vs_unit_accel_db), omnidirectionality 0.000-0.005 dB, 2 m -> 4 m spreading 6.0205-6.0206 dB, convergence sub3/4/5 = 0.0204 / 0.0051 / 0.0013 dB (sub 5 = 10,242 dofs full domain, solved on beat_cpu in 34 s because it does not fit CUDA). Please confirm the acceleration reading is acceptable for CP-7a #1; it uses only the documented convention and the absolute match is the stronger evidence.
2. The icosphere + gmsh 2.2 writer are in search/selftest.py, the scoped exception the task file grants. Nothing else in the tree writes meshes.
3. LIVE BUG found and fixed: the Julia host resolves a RELATIVE mesh path against its own cwd. `search --resume runs\<dir>` failed every solve ("opening file ... No such file"). evaluate() and cma._prepare now resolve run_dir to an absolute path (test added). The 10 failed records that run wrote to the first dataset were moved aside with that dataset (scratch/polluted/), and the live chain was re-run from empty runs/ cache/ dataset/ directories.
DECISIONS the contract left open (all minimal; rule on them if you disagree):
4. terms in Evaluation.terms are RAW (unweighted); weighted = weights[k]*terms[k] (objective.weighted_terms). Key set is always TERM_KEYS + n_nan, n_in_band, di_estimated. A term whose every in-band value is NaN is set to NAN_TERM_FILL = 30.0 (finite, worse than a working design, far below the 1e3 failure penalty). Out-of-contract number, flagged. Target.freq_weights is not used (the contract defines no semantics for it). n_nan counts in-band FREQUENCIES with an unmeasurable input.
5. DI from the solver's theta-phi balloon: metrics/compute.py is not mine and assumes equal weights. search/evaluate.py:metrics_from_response computes the sin(theta)-weighted DI with di_from_balloon(weights=...) per frequency and hands compute_metrics a one-column balloon holding that weighted power, so every metric/scalar/di_source comes out of compute_metrics unchanged and DI is exactly the weighted one (tested against the exact cardioid DI 4.77 dB; equal weights are off by >0.25 dB). A balloon without meta['balloon_grid'] is treated as equal-area.
6. Cache/resume semantics: (a) in-run memo `ctx.known`, preloaded from search.ndjson, serves successful rows AND deterministic failures (invalid geometry, mesh too large); a hit writes no ndjson row, no dataset record, consumes no budget. Solver failures are not memoized (a retry may succeed). (b) cross-run solve cache cache/solve/<design>-<mesh>-<solve>/ (hit needs ok:true) re-scores the stored Response with the CURRENT weights; it appends an ndjson row flagged cached and a dataset record only if the store has none for (design, mode, ok). (c) --budget counts non-cached evaluations of THIS invocation, the seed included, checked before every candidate, so a run can stop mid-generation (the partial generation is not told to CMA); cma maxfevals is deliberately unused. (d) run.json stats are cumulative over resumes (from the ndjson); the last invocation's own numbers are under last_invocation. A resume starts best from the best row already on disk, so a short resume cannot overwrite best.json with a worse design (live-found, test added).
7. Dataset: one record per NON-CACHED evaluation (failures included); mesh.grid.available is True (the grid is regenerable through hornlab_mesher.config_builder.build_point_grid from the recorded params; it is not stored per record), angular/length segments are read from the mesher config (defaults 64/32). The trace fraction is a CLI flag/argument (--trace-fraction, default record.DEFAULT_TRACE_FRACTION 0.05), not a YAML key (none exists in the contract); traces come from BeatBackend.solve_traced on the ORIGINAL solve.
8. Report: convergence, stacked term bars and beamwidth/DI-vs-frequency (with f_break/f11 marker lines and the target band) are small inline SVGs written in report/html.py because hornlab_plots has no equivalent and the task asks for them; all physics PNGs (heatmaps, polars, DI, impedance) come from hornlab_plots, no matplotlib import. The noise-floor box uses NOISE_FLOOR_INPUTS (idempotence 3.6e-5 dB, full-vs-quarter 0.031 dB, beat-vs-bempp 0.055 dB from the task 05 report; epw=6 discretization error NOT YET MEASURED, CP-7c), overridable via run.json["noise_floor"]. It says the floor is a lower bound until CP-7c is done.
9. OBJECTIVE SCALE (task asked to print the terms and flag a 100x term): osse_baseline seed, raw/weighted: cov 19.22/19.22, rip 1.496/1.496, di 0.286/0.086, dislope 0.193/0.096, flat 3.388/1.694, load 0/0, J = 22.59. cov is 224x the weighted di term. This is the SEED being far from the 75x45 target (bw_h about 95, bw_v about 84 deg), not a wrong divisor; the /100 and /10 are in the frozen contract, so I did NOT change them. If you want di/dislope to matter during the search, raise their YAML weights (they are data, not code).
10. Seed J is reproducible across processes (osse_baseline 22.5921 twice; search_smoke 22.0678 twice and an identical 60-evaluation trajectory in two separate searches): GPU nondeterminism is below anything CMA sees.
11. verify mode: verify and final meshes still equal the screen mesh (bands are clipped to band_hi), so `verify` differs from `screen` only by the 25-point frequency grid and the larger balloon; screen vs verify J differed by 0.04-0.35 on the top 3 designs, which is a measure of how much the 12-point screen grid can mis-rank.
12. search_smoke is much cheaper than the plan assumed: 580-2,880 dofs, 4.2 s/candidate (mesh 0.45 s, solve 4.15 s), 847 candidates/h => 1,000 evaluations = 1.2 h, 10,000 = 11.8 h. osse_baseline's seed alone is 3,850 dofs / 18 s (first solve, includes JIT).
What I need decided: item 1 (acceleration reading), items 4, 5, 6c, 7 as listed.

## 2026-10-13  task-09  Wave 3 senior rulings + CP-7 results (RESOLUTIONS, append-only record)
What I was doing: Wave 3 — the CP-7 physics gate (verifier lane, oracle) and the senior rulings over every open
NOTES_FOR_SENIOR block (rulings lane, oracle). Both ran; the user confirmed/adjusted the rulings. This block is the
durable record so no future agent has to re-derive any of it from chat.
CP-7 results (all PASS, pasted output in the verifier report, mirrored in docs/CONTINUITY.md):
  - CP-7a analytic sphere PASS: R(ka) spread 0.020 dB (<0.5), omnidirectionality <=0.005 dB, spreading 6.0205-6.0206 dB,
    convergence sub3/4/5 = 0.0204/0.0051/0.0013 dB (monotone). Acceleration-drive reading CONFIRMED (the raw
    24.06 dB/octave constant-velocity spread is expected, NOT a failure).
  - CP-7b two solvers PASS: beat_cuda vs bempp_cpu 0.039 dB overall (<0.2 dB).
  - CP-7c mesh convergence PASS on a REDUCED band 500-2500 Hz (quarter, symmetry) because the seed at epw=18 over the
    full band needs ~40k quarter dofs (OOM). GATE met: epw=6 vs epw=18 -> mean|dbw_h|=0.287 deg (<2), mean|dDI|=0.028 dB (<0.3).
  - CP-7d symmetry PASS: max asymmetry 4e-6 dB (imposed symmetry -> solver noise floor); M6 full-vs-quarter on the SEED
    = 0.023 dB (<=3 kHz).
  - CP-7e plausibility PASS (borderline): f0 = 343 Hz (H) / 480 Hz (V) from mesh bbox + measured beamwidth, both below
    the 500 Hz band floor; DI-vs-beamwidth max diff 2.15 dB (slightly over the 1.5 dB guideline, well under the 3 dB
    "computed wrong" threshold); f11 = 5653 Hz sits just ABOVE the clipped 5500 Hz band -> onset NOT resolved.
  - CP-7f noise floor = 0.039 dB (two-solver disagreement dominates; epw=6 DI discretization 0.028 dB just below it;
    idempotence 3.6e-5 and asymmetry 4e-6 are ~1000x smaller). Report's prior "0.055 dB, epw=6 unmeasured" is superseded:
    the floor is NOT mesh-limited and was already the floor.
RULINGS (each block -> outcome -> change applied):
  1. task-08 item 1 (acceleration drive) -> CONFIRM (no waiver; the absolute unit-acceleration match 0.016-0.036 dB is the stronger evidence).
  2. task-06 "-6 dB" half-pressure (-6.0206) -> CONFIRM.
  3. task-06 di_from_cuts clamp (bw>=180 saturation; both>=180 -> omni DI=0) -> CONFIRM.
  4. task-06 ripple ddof=1 (sample std) -> CONFIRM; the earlier tiling study's sigma convention is NOT recorded anywhere (evidence gap, no code change).
  5. task-06 small items -> CONFIRM: constants.py comment now says "throat diameter" (edited); coverage_from_room band kwarg ok; 512-pt DI quadrature bias (narrow-beam +0.23 dB) affects no gate.
  6. task-03 no YAML freq-grid key -> CONFIRM (grid shape is frozen; a user key would silently split the dataset label space).
  7. task-03 CP-1 test 3 angle step (18000 % (n-1) == 0) -> CONFIRM.
  8. task-03 ICW coverage_angle_deg -> CONFIRM HALF-angle (read from mesher source: theta0 < coverage_angle < 90); "UNCONFIRMED" removed from families.py + YAML.
  9. task-04 sectioned to_mesher_config -> CONFIRM (mesher silently ignores top-level max_triangles; tests pin it).
  10. task-04 vs task-03 mesh_spec -> OVERRULE: config.mesh_spec now calls sizing.max_triangles_for (single source, honours dof_per_triangle=0.51). EDITED config.py + docstring (was a 2% drift). Pass mode= to build_mesh -> CONFIRM.
  11. dof caps + band_hi lowered -> CONFIRM (user: "keep the lowered top band edges; override only with a smaller seed or fewer epw").
  12. task-04 midpoint-fill -> USER OVERRULED the silent fill for kappa0/theta1_deg: explicit seeds added to examples/icw_termination.yaml (kappa0 0.25, theta1_deg 16.0 keep geometry); the fill remains only as a defensive net (test rewritten: test_design_space.py).
  13. MeshConsistencyError taxonomy (not swallowed) -> CONFIRM.
  14. task-07 traces.sample_fraction / lib_shas=5 / one-npz-per-record -> all CONFIRM (phase-2 must use DatasetStore).
  15. task-08 raw terms + NAN_TERM_FILL 30.0; sin(theta)-weighted balloon DI; cache/resume/budget semantics; dataset record choices -> all CONFIRM; Target.freq_weights stays unused (contract defines the field with no semantics - gap).
Also applied: record.py excitation note now states the unit-ACCELERATION convention (user edit); new tests/test_mesh_pin.py (fails on a silent HornLab pin bump) and hornlab_search/mesh/grid.py + tests/test_mesh_grid.py (single seam over build_point_grid, issue #9).
RESIDUAL RISKS (recorded, NOT resolved - for phase 2 / post-Wave-3):
  1. epw=6 discretization above ~2.5 kHz is UNMEASURED (the epw=18 reference cannot be built there on this 8 GB card); a
     systematic epw=6 bias in the 2.5-5.5 kHz screening band would bias every ranking, and no test catches it.
  2. The higher-order throat mode f11 (5653 Hz on the 1.4 in seed throat) is never exercised - the screen band clips at 5500 Hz.
  3. DI-vs-beamwidth is NOT a regression test (only the analytic cardioid/dipole closed forms are); the real seed shows
     2.15 dB max balloon-vs-cuts difference, the known non-separable-rectangular signature.
  4. Secondary: the cross-run solve cache did not dedup the seed across separate `run` then `search` invocations (both
     cached:False), so the seed was solved twice and the dataset holds two seed records.
What I need decided: nothing blocking. Phase 2 (11_PHASE2_SURROGATE) is "separately and later"; post-Wave-3 follow-ups
(widen a_deg/exponent bounds, run the other 4 example configs for a multi-family dataset, browser-check report.html) are
the natural next work, not part of Wave 3.

## 2026-10-14  cp-8d (local GPU box)  Stage A train failed twice on real data: epochs 300 then 600; propose/round NOT run
What I was doing: CP-8d step 1 of the runbook — `surrogate train --config examples/osse_baseline.yaml` on the real OSSE
pool (all 8 gate inputs are real BEM records; 5 gate measurements per table). CPU-only torch.
What happened (exact gate tables):
- epochs 300:  spearman 0.96734 PASS | topk_overlap 5 (need >= 12 of 20) FAIL | bw_mae_deg 2.11007 (need < 2.0) FAIL |
  di_mae_db 0.28669 PASS | invalid_accuracy 0.85714 PASS | monotonic_flips 0 PASS. Held-out 285 (< 500). Exit 1.
- epochs 600:  spearman 0.98613 PASS | topk_overlap 15 PASS | bw_mae_deg 1.70415 PASS | di_mae_db 0.23190 PASS |
  invalid_accuracy 0.95238 PASS | monotonic_flips 1 (need == 0) FAIL. Same pool. Exit 1.
Both: pool considered 2034 (all OSSE-family records incl. throat_adapter), selected 1501,
skipped_grid_mismatch 533 (133 search_smoke-grid + 400 throat_adapter-grid records), skipped_bad_arrays 0,
1 duplicate dropped before the cluster holdout, objective delta (recomputed vs stored) 0 — zero weight/target drift.
What I tried: the runbook's own fix list in order — more epochs (300 -> 600: every measured gate IMPROVED, but
monotonic_flips went 0 -> 1); --lib-sha is moot (every record carries one lib_sha, b922e807a5+38544d214b).
`propose` / `surrogate round` were NOT run (runbook: propose only when gates pass; "do NOT use the model" otherwise).
Per hard rule 8 (failed twice on the same step): stopped and appended this block.
What I need decided: (1) approve the remaining runbook fix — an OSSE top-up of ~1900 records
(`search --config examples/osse_baseline.yaml --resume runs/20261013T123136Z-screen-ca15be --budget 1900`,
~10.2 h at the measured 187/h) taking the OSSE pool to ~3400 so held-out clears the 500 floor and the formal
gates can legitimately pass; (2) is monotonic_flips = 1 at 600 epochs expected sweep-boundary/validity-boundary
noise (the oracle's earlier reading of sweep_sign_flips' tolerance vs invalid-region crossings), or a genuine
model defect to fix in code (NOT by touching gates.py thresholds)? Repro command is the epochs-600 line above;
training is seeded/deterministic. (3) Should the built `surrogate round` helper ever be run as a clearly-labelled
DIAGNOSTIC on a gate-failed model, or stay unusable until a formal pass (current behaviour per the runbook)?

## 2026-10-14  cp-8d  ADDENDUM: monotonic_flips diagnosed - mixed causes; the gate is marginal (1-2 of 50), not a hard defect
What I was doing: answering this file's cp-8d question (2) with a read-only sweep replay on the saved epochs-600
bundle (no gates/code touched; throwaway script in temp; CPU only).
What happened (exact numbers): `sweep_sign_flips` seed 0 reproduces flips = 1/50. The flagged sweep (dim 0):
  y    = 18.0778, 17.0189, 16.4122, 16.4233, 17.1195, 18.2263, 18.5035, 16.9034, 1000, 1000, 1000
  p_ok = 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 0.996, 0.569, 0.021, 0.001, 0.0
  tol = 1.0 (INFLATED to 1 J by the 1000-penalty row scaling max|y|); kept diffs -1.06, +1.11, -1.60, +983
  -> sig [-1, 1, -1, 1] -> 3 sign changes -> flip. The zig-zag happens in the predicted-validity TRANSITION
  band (p_ok 0.996 -> 0.569): the metric predictions degenerate as the line approaches the invalid pocket.
Seed-stability (seeds 1-5, still read-only): flips = 1, 1, 2, 2, 2 of 50 every time. The flagged sweeps are
THREE distinct kinds: (a) invalid-transition degeneracy as above; (b) GENUINE model undulation on fully-valid
lines (p_ok >= 0.98 throughout): +1.35 J / +3.7 J shapes (seed 1 #6: 12.6 -> 15.3 -> 13.0; seed 3 #41:
10.4 -> 11.1 -> 10.0), 1.4-2.2 J (seed 4 #3) — real wiggles worth 10-30 % of the local y range; (c) tiny-wiggle
sensitivity: the tolerance 1e-3 * max(1, max|y|) lands at 0.021-0.023 J on near-flat tails, so +-0.05-0.3 J
undulations count as sign changes (seed 4 #30: 3 changes from wiggles all under 0.35 J).
What I conclude: the failure is NOT purely an invalid-boundary artifact — kinds (b) and (c) are real. The model
is slightly rough on valid lines AND the flat tolerance makes the gate marginal. Flip rate 2-4 % of sweeps; the
gate demands zero. Five of six gates have real margins; this one is a hair over.
What I need decided: (i) confirm "more data + retrain" as the fix for (b) — my recommendation, tied to question
(1) of the prior block (the ~10.2 h OSSE top-up); (ii) a ruling on the sweep-tolerance SEMANTICS for (c) — e.g. a
tolerance based on the sweep's LOCAL y-range rather than the 1e3-inflated global max — that is a gates.py
semantics change (NOT a threshold change) and gates.py is frozen, so it is the owner's call; (iii) whether (a)
should be reported as its own category (invalid-boundary crossing) instead of masquerading as a zig-zag.

## 2026-10-14  senior reviewer (cloud)  FREEFORM sculpt, hardening, mesher feature request, naming question

What happened: user asked (in chat, 2026-10-14) to unlock FREEFORM wall control points, file a wall-port feature
request, and harden before the local merge; user explicitly authorized edits outside phase-2 ownership for this.
Edits outside the reviewer's own paths, made on that authorization (each tested):
  - dataset/store.py (task 07): to_training_arrays read X with params.get(key), so FREEFORM search keys (paths such as
    profileH.points.2.1, and the 'exponent' alias) came back NaN; the surrogate then filled them with 0.5. Now resolved via
    families.param_get. Test: tests/test_dataset_store.py::test_freeform_path_and_alias_keys_fill_X (fails on old code).
  - search/evaluate.py (task 08): throat_radius_m returned None for FREEFORM (no r0_mm) so f11 was never computed; now
    uses anchor 0 of the two meridians (min). Test: tests/test_design_freeform_sculpt.py.
  - cli.py (task 08): new `compare <run_a> <run_b>` (report-only metric differences between two solved runs).
  - surrogate/features.py: unit_matrix raises on NaN instead of filling 0.5 (issue #13 item 10; not in local e0b9b61).
  - surrogate/train.py + cli.py: training refuses ok records whose di_source != 'balloon' (issue #13 item 5; not in
    e0b9b61); propose with 0 designs exits 1. Test: tests/test_surrogate_hardening.py.
  RECONCILIATION: the cloud's own F1-F4/F6/F7 duplicates were DROPPED in favour of local e0b9b61/11304f6 (what CP-8d ran
  on); branch ccr-455d2184-yj5zk4 was rebuilt on top of 622776a with only the non-duplicate items above.
  - examples/ (03/04): new freeform_sculpt.yaml + two symcheck configs. freeform_hv.yaml NOT touched (CP-8c run 3 uses it).
FREEFORM findings (cloud, real mesher b922e807a5 installed, mesh only, no solve):
  1. Dotted-path bounds into profileH/profileV points already worked in DesignSpace; "UNRESOLVED" in freeform_hv.yaml
     was about policy, not mechanics. freeform_sculpt.yaml searches 8 anchor radii + 2 mouth angles + the superellipse
     exponent (11 knobs). z, throat radius and throat angles pinned; anchor radius ranges disjoint and increasing.
  2. Mouth angle 40-90 deg failed 14/41 samples (outer-shell curvature guard at t~1); 35-70 failed 1/41; with throat
     angles pinned 41/41 mesh. Unpinned H/V throat angles trigger the mesher warning "throat tangent angles differ by
     more than 5 degrees; the circular source-cap transition may be inconsistent" -> pinned.
  3. FREEFORM is mirror-symmetric about both planes by construction, so quadrants "1" applies (mesher reports native
     symmetry yz+xz, build.py's check passes). freeform_hv seed: 710 quarter dofs vs 2655 full. freeform_hv.yaml's comment
     "FREEFORM H/V differ; full domain" is a misreading (H != V does not break the mirror symmetry) -- change it only
     after CP-8c and after the GPU symmetry check below. UNMEASURED: full-vs-quarter SOLVE agreement for FREEFORM
     (CP-7d was OSSE: 0.023 dB). Check: examples/freeform_sculpt_symcheck_{quarter,full}.yaml + `hornlab-search compare`.
     No pass threshold is frozen for this; the reviewer proposes "every dB metric max |diff| < 0.1 dB (the ~0.1 dB noise-floor
     scale named in 11_PHASE2_SURROGATE section 3) and beamwidth within 1 deg" as a provisional bar -- USER/SENIOR TO RULE.
FEATURE REQUEST for the mesher author (do not modify the mesher; rule 1): wall ports / side entries (holes in the horn
wall feeding secondary drivers, as in multiple-entry horns such as JW Sound's Solana). The mesher has no such feature,
so multiple-entry designs cannot be modelled. Needs: port position (z, phi), size, shape, and a separate source tag per
port so BEAT can drive it.
NAMING QUESTION (unresolved, flagged by the user): docs call the HornLab author "Collin"; the packages live under GitHub
user m3gnus and the user refers to the author as Magnus, and says a different person (Colin) proposed the NN surrogate.
docs/plan/** is frozen; a correction must go in a non-plan doc. Who is who: USER TO CONFIRM.
What I need decided: (a) the FREEFORM full-vs-quarter bar above; (b) the naming correction.

---

## 2026-10-22  orchestrator-merge-lane  main FF to cloud tip 6d1d5c7; GPU-run summary layer committed
What I was doing: senior inventory of remote branches/PRs (Hornfab; Hrns repo is empty and holds nothing), then sandbox-merge of the Claude Code cloud branch ccr-455d2184-yj5zk4 (6d1d5c7) into main and push.
What happened (exact output): fast-forward 2a7bafb -> 6d1d5c7 (22 commits, +10601/-44... see commit msg); oracle pre-merge review: SIGN OFF (152a829 correct/additive, chain clean, nothing lost: git log --all --not 6d1d5c7 empty); sandbox worktree at 6d1d5c7: compileall clean, pytest 533 passed / 0 failed (436.9 s).
What I tried: normal FF merge only (strict ancestor), no rewrites; PRs #12/#14 closed as superseded.
What I need decided: (a) whether to delete the merged remote branches (claude/wave-3-... and ccr-455d2184-yj5zk4) now that main contains them - defaulting to KEEP; (2) Boundary Lab 0.5.0 integration plan (PROPOSED, docs/BOUNDARY_LAB_INTEGRATION_PLAN.md) awaits user approval; (3) oracle follow-ups recorded in ISSUES 2026-10-22 (compare empty-freqs edge, exponent alias first-station doc note).
NOTE: user-approved exception committed - docs/evidence/runs/ holds the summarized layer of all 7 GPU run dirs (108 files ~16.6 MB + manifest; designs/ raw blobs remain gitignored).

## 2026-10-22  senior reviewer (cloud)  Boundary Lab learnings: edits outside own paths (user-authorized)

User authorized (chat, 2026-10-22: "make these changes in the cloud ... merge into local") edits beyond phase-2 ownership:
- task 04: `mesh/build.py` (read_msh_summary return_arrays; topology checks after read-back and on cache hits), NEW `mesh/topology.py`, `tests/test_mesh_topology.py`.
- task 05: NEW `solve/phasor.py`, `tests/test_solve_phasor.py`.
- task 06: NEW `metrics/spinorama.py`, `metrics/beam_shape.py` (+ tests; written by a Sonnet subagent, reviewed and wired by the reviewer).
- task 08: `search/evaluate.py` (`directivity_extras`, report-only scalars), `search/rundir.py` + `search/cma.py` (runtime provenance), `report/html.py` (one line per design), `tests/test_search_directivity_extras.py`, `tests/test_search_provenance.py`.
Rulings requested: (1) early rejection policy (BL_LEARNINGS s2 item 4) before any implementation; (2) whether `beam_p_mean` / `spdi_*` should ever enter J (reviewer: NO until a verify-resolution balloon validates p).

## 2026-10-24 (orchestrator, senior pass M4 recon / exp-1): point-grid curl acceptance — VERDICT + closure route

Question (WP9b 9b.3 step 3, "first thing to test"): does the pinned mesher's point-grid builder accept a
profile that turns back on itself? Probe `C:\Users\hunte\Hrns\AppData\Local\Temp\opencode\grid_curl_probe.py`
(offline, CPU/gmsh only; explorer lane), exact Le Cleac'h march (jmlc_reference.py), fc 800 Hz, T 0.8, 1"
throat (D_mm 25.4 = DIAMETER), phi0 5 deg half-angle, n_phi 25 quarter rows, dl 1 mm.

- **VERDICT: YES — self-turning (non-monotone x) profiles build. No fork mesher change for acceptance.**
  stop 200 deg: rollback 24.80 mm, OK 0.21 s, 232 verts / 396 tris; stop 240 deg: rollback 29.58 mm, OK
  0.24 s, 243 / 417; monotone control (stop 90): OK 0.90 s, 191 / 322. Surface authoring has no monotone-z
  assumption: `_validated_grid` checks shape/finite only (point_grid_surfaces.py:622-630), bspline patching is
  chord-based (_occ.py:74-101, 528-580), postprocess handles non-monotonic point grids (mesher.py:509-512),
  rollback-aware open-shell orientation in normals.py:80-134.
- **BUT the literal WP10 call is NOT BEM-usable**: `closed=False, symmetry_planes=("x","y"), no outer_points`
  resolves to BARE mode (inner wall + throat cap only; build_mode at geometry.py:322-330) and
  `mesh/topology.check_surface` rejects it for control AND curl (open mouth rim off symmetry planes). This is
  a closure-mode issue, not a curl rejection.
- **Working closure route: FREESTANDING with explicit `outer_points`** (in-plane normal offset of the profile
  by wall_thickness_mm, per Fourcade eqs 28-29: x_d = x + t*cos(phi+90), y_d = y + t*sin(phi+90)) — both
  curled stops build AND pass bbox + yz+xz symmetry + topology (200 deg: 432 verts / 768 tris; 240: 526 / 952).
  `wall_thickness_mm` alone does NOT synthesize an outer shell (point_grid_freestanding.py:283-284 raises
  without outer_points) — WP10 must build the offset grid as the plan's step 4 says.
- infinite_baffle closure (tag 12 mouth_aperture) refuses a rollback: "mouth ring to be the front-most z
  station ... protrudes through the baffle plane to z=24.7959 mm" — curled horns must use freestanding.
- Caller contract measured: `PointGridHornGeometry(inner_points=P_mm (n_phi, n_s, 3) phi-major,
  closed=False, symmetry_planes=("x","y"), wall_thickness_mm=3.0, source_shape=1 (rounded cap),
  source_auto_angle_deg=phi0)` + `build_mesh_with_info(geom, MeshDensity(throat_res_mm, mouth_res_mm,
  rear_res_mm, max_triangles, allow_large_mesh), output_path=..., scale_to_metres=True)`; import
  PointGridHornGeometry/MeshDensity from hornlab_mesher.geometry (not top-level). jmlc_reference returns
  METRES while the grid wants MM (x1000); row k = same arc-length fraction l/L0(phi) for all phi.
- Freestanding outer-ring quirk (non-blocking, candidate future FORKS note): `_outer_wall_axial_ring_indices`
  (point_grid_freestanding.py:116-128) drops rings at the max-z plane = the 90-deg station for a curl, leaving
  a ~1-station chord in the outer return wall there; it still builds and passes topology.
- Self-approach margins measured: min true distance 19.6 mm (200 deg) / 18.5 mm (240 deg) — plan's refuse line
  (2t + 2 mm = 8 mm at t=3) leaves generous room; quality gate "report" flagged 8 slivers (~1%) at
  mouth_res 12 mm (min angle ~5.4 deg) — a quality review/finer mouth res is advisable for T1-T7 configs.
- Installed mesher == fork pin b922e807 (65/65 files byte-identical). Repo bbox band is [0.02, 5.0] m
  (mesh/build.py:37-38), not the plan's 0.1-1 m wording.

## 2026-10-24 (orchestrator, M2 fused-CUDA pass): flag-off CUDA solves are NOT bit-deterministic — even on the base pin; WP15 determinism test rebarred with evidence

Finding during `tests/test_solve_beat_fused_cuda.py` (M2 work order step 3): test 2 asserted
`np.array_equal` (zero tolerance) for two back-to-back flag-off solves of the same spec. It FAILS on the
fork @ fa99ee5 with max |d spl_h_db| ~9e-8 dB — and identically (max ~1.6e-7 dB, same assertion) on the
BASE PIN 38544d2 after a `pip install --force-reinstall` rollback (`runs/m2_fused_cuda/fused_gpu_test.log`,
`runs/m2_fused_cuda/det_check_base_pin.log`). The CUDA assembly/solve runs Float32 with order-varying
reductions: ~1e-7 dB (one float32 ulp at these levels) between identical requests is upstream physics,
pre-existing, not introduced by the fork (the ladder A/Bs, old-vs-new runs days apart, show the same
~1e-6 dB floor). NOT rule 8: diagnosed in one pass with the base-pin reproduction.

Action taken (rule 7 evidence trail): the assertion was replaced by a documented floor
`max |d spl_h_db| <= TOL_DET_DB = 1e-4 dB` with a `[measured]` print of the actual diff
(test_solve_beat_fused_cuda.py::test_flag_off_reproduces_itself_from_a_clean_host; docstring carries
both measurements). 1e-4 dB is 3 orders above the measured floor and ~400x below the CP-7f A/B bar
(0.039 dB), so any real path/cache/host mixup (full-dB moves) still fails. Oracle to adjudicate.

Harness calibration note (fixer lane): the TOOLCHAIN M1 res->dof table came from a SMALLER horn;
`examples/osse_baseline.yaml` seed at quarter 3/1.5 mm meshes to 87,240 tris / 43,993 dofs. The M2
ceiling sweep therefore calibrates mouth-res per target (6.72/5.74/5.02/4.45/4.06 mm for ~8.9k/12k/
15.7k/20k/24k quarter dofs), verified by `--mesh-only` probes (6.655 -> 17,894 tris / 9,117 dofs).
Harness: `tools/measure_fused_ceiling.py`.

## 2026-10-25 (orchestrator, M4 pass): Le Cleac'h stays BLOCKED under R9 (owner ruling) — candidate source on record; nothing improvised

What happened: the M4 work order blocks `lecleach` (T1) — "no implementation without a human-supplied verifiable
published construction reference; the ETF PDF/threads are not usable" (owner ruling 2026-10-25). Per the pass
order this block records the CANDIDATE SOURCE found in the senior-pass research, without acting on it:
Fourcade 2015, "Calcul du Pavillon Le Cléac'h" (16 pp., French;
`unepassionaudiophile.fr/wp-content/uploads/2018/01/Pavillon-JMLC.pdf`) — construction eqs 10–27, the JMLC 2007
spreadsheet recurrence (eqs 1–8), the offset-profile formula (28–29), and a numerical reference case (fig. 7 +
table p.13). Report 4 §9b.0 scored it "primary/secondary, verifiable; this satisfies the R9 gate", and §9b.2's
validation table (fc 400 Hz, T 0.8, throat Ø25.4 mm, exit half-angle 8°, dl 1 mm, c 344 m/s; L0/S(L0)/width
rows, our reference implementation's numbers quoted) is the ready-made comparison; the known open item is the
0.9 % width gap (9b.2). What I need decided: (a) does the owner accept the Fourcade PDF as the R9 reference
(if yes: T1 `lecleach_exact` may ship in a later pass after the ±2 mm/±2 %/±1 % validation table passes);
(b) whether the owner then also names the 0.5-mm rename gate satisfied (Report 2 §3) vs keeping `spherical_salmon`.

## 2026-10-25 (orchestrator, M4 pass): OWNER DIRECTIVE closes the R9-Le Cleac'h question — lecleach SHIPPED LIVE after R9-J PASSED

Superseeds the block above (kept for the record). Later the same day the owner directed in chat — verbatim:
"I don't really care about the authorship I just wanted to be right and I will definitely want to use it ... I
want to integrate this" — accepting the Fourcade 2015 PDF as the verified construction and waiving the
attribution formality, with the verification bar intact. Actions taken (all in this pass, pre-commit):
(1) librarian lane FETCHED the Fourcade PDF and read fig. 7 with its inputs — finding the senior plan's
§9b.2 premise bug: the 8.0 deg exit is the INCLUDED angle, so phi0 = 4.0 (the 0.9 % width "open item"
closes at exactly 0.00 mm discrepancy; dated corrections in `docs/research/typologies/JMLC_LECLEACH_RESEARCH_2026-10-25.md`).
(2) `lecleach_exact` (exact Fourcade eqs 10–27/42–43) implemented and routed only after the R9-J gate test
PASSED in-lane: width 467.30 mm vs published 467.30 (0.00 mm), 2phi1 8.552 vs 8.55 deg, L0 within ±1 mm
(512/511 at 360 deg), mouth areas ≤1.31 %, length +0.44 mm (`tests/test_design_generators_lecleach.py`).
(3) Rollback ships via the WP10 GRID rows route (stop 120–240), FREEFORM ≤88 deg interim; `spherical_salmon`
(own neutral march) ships as a separate distinct generator. Answers to the two questions above: (a) YES —
Fourcade accepted (owner directive + fetched PDF); (b) BOTH ship: `lecleach` (verified exact) and
`spherical_salmon` (different construction, neutral name). GUI/`__init__` staleness fixed; old gated-stub
`examples/typologies/lecleach.yaml` deleted. Note: the earlier same-day "stays BLOCKED" text in the
`WP9_WP9B_GROUNDING` dossier §5 records the pre-directive state; a dated supersession note is appended there.


## 2026-10-25 (GUI-integration orchestrator) - OWNER DIRECTIVE: ALL CAD work STOPPED + DEFERRED (GUI-only round)

Owner in chat: "stop that agent ... do not work on CAD shit right now -- only touch files related to
the GUI itself." Scope note: this session is GUI-only (hornlab_search/gui/ + GUI tests + GUI docs); the
backend M5/M6 stream belongs to the parallel orchestrator session -- its live CAD/back-end edits in
config.py / design/families.py / mesh/build.py are NOT mine and were not touched; stopping THAT stream
requires its own orchestrator/owner (please read this note).

Deferred items (from my cancelled fixer lane, design finished, code REMOVED from the working tree to
keep file diffs lane-pure -- nothing lost, re-implementable from this note):
1. CAD STEP inventory mapping in run_detail -- step_files_detail[i].inventory should resolve: a
   `<name>.inventory.json` sidecar WINS when present; else `designs/<hash>/mesh_meta.json["cad"]`.
   The cad block's REAL key names (read from mesh/step_build.py at the M5B landing): face_inventory
   = {"driver": 1, "wall": N} (NOT "inventory"), tool_sha256 (NOT tool_sha), tool_path, solid.solids,
   solid.all_shells_closed. Only-present-fields -> {faces: [{label, count}], solids, closed,
   tool_sha256, tool_path}. STEP filename -> design hash via regex `_rank\d+_([0-9a-f]{6,40})\.step$`.
2. cad_route solve-group marker -- the cad recipe is PER DESIGN (Design.params["cad"]; config.yaml
   carries none), so the run-level proxy is the best-objective row's mesh_meta.json["cad"] block
   (seed row if nothing succeeded) -> solve_group.cad_route: true (only-when-non-default).
   Consumers planned: G4 STEP chips + a "cad STEP" G1 badge (both render automatically whenever the
   reader emits them).
3. cma_files run_detail key (NOT CAD -- deferred only because data.py was co-edited): list every
   pycma log the C-5 route serves (top-level cma/ + each cma/restart_k/, CMA_LOG_NAME-matched,
   {path (run-relative), name, size}, sorted) -> restart-card DIRECT file chips in app.js. A full
   working implementation existed and was removed with the sweep; trivial to restore.
4. source_profile_alpha pin test only remaining -- the solve-group fingerprint ALREADY picks up
   solve.source_profile_alpha from the M5B config (real runs badge "source plug a=..." automatically);
   only the dedicated fixture test was pending (NOT CAD-related; queue with the next GUI pass).

Everything above is GUI-side display work over committed M5B artifacts -- zero solver/mesher changes.
Deferred at owner direction 2026-10-25; resume whenever the owner lifts the CAD hold.

## 2026-10-25 (GUI-integration orchestrator) - TODO: denser balloons + denser frequency grids on
higher-tier runs (W7 in docs/NEXT_DEV_PRIORITIES.md; research basis 12_RESEARCH_BASIS.md section 12)

Owner priority 2026-10-25: raise verify/final-tier data density toward Boundary Lab-class fidelity.
BL reference numbers (docs/research/boundary_lab_0.5/bl_inventory.md): balloon_angle_precision_deg
default 2.5 deg clamped 0.5-15; equal-area Fibonacci point count = round(41253/angle^2) (~6,600 points
at 2.5 deg, ~41,253 at 1 deg); freq_count 41 log-spaced 200-20,000 Hz; spherical DI =
-10*log10(mean(10^(SPL_rel/10))) over that equal-area balloon (a plain mean ONLY because the sampling
is equal-area). Our targets: solve.balloon_points_verify from the M3/WP5 512->1024->2592 ladder into
1,000-6,600; verify-solve frequency count from 25 toward ~41 log-spaced (grid.verify_points_per_octave
/ a NEW named grid group per the W3 contract rule if the solve-spec hash changes). Gates: the M3/WP5
measured delta-DI ladder decides how much density buys accuracy; GPU cost -- balloon points bill field
evaluation (not dofs), freq count bills linearly per solve; stays OFF the 8 GB 4060 search tiers
(screen keeps 12 freqs / light balloon). Feeds the W6 web Balloon view: its sin(theta) unequal-area
layout must be interpolated on the sphere, not the index grid, at any density. Full write-up:
12_RESEARCH_BASIS.md section 12 (owner-directed appendix; BL source recon; GPL-3.0 attribution carried).

2026-10-25 (owner-directed diagnosis + record request): why the puckered/figure-8/bullet outline
shapes never appeared in the owners own search passes, and how the machinery actually works.

The owner asked: I thought the software randomly tweaked knobs with a GA and could reach those shapes without
layers - why have I never seen them? Answer recorded verbatim-detailed in 12_RESEARCH_BASIS section 13.8 +
P8 in NEXT_DEV_PRIORITIES. Compact form:

1. The owners mental model is correct: ONE CMA-ES run, all knobs as simultaneous genes, sampled inside the
   configs bounds, scored on balloon/beamwidth/DI - no layering is needed. The shapes knob families exist
   (the per-azimuth stop/fc harmonic laws, the G8/G9 terms; and the 2026-10-25 additions: signed x_amp,
   the odd-cosine eps_m (full ring), the even-lobe mouth ripple).
2. Why the passes still returned smooth shapes, three stacked causes (all measured 2026-10-25):
   (a) the coverage terms equal-weight mean over the screen band let the physically-uncontrollable low band
       dominate (61-87 percent of cov loss below the K-law break; dislope took another 30-42 percent) - the
       search could not reduce it and optimized the wrong margins instead. FIXED 2026-10-25: objective v3
       (the below-f0 mask + freq-weighted cov) + the K-law feasibility preflight recorded per brief.
   (b) every shipped typology seed sat at x_amp/bend/ripple = 0 with tight bounds: a short screen run is a
       seed lottery around a smooth seed (40-110 evals never reach a figure-8 outline combination).
   (c) no objective term reads the 45/135-degree diagonal directions where the puckered outlines act (the
       balloon stores them; P8b is the pending scoring decision).
3. The collaborators staged-gene document (verified against Tritonia/seg-horn primaries, section 13.7) is an
   OPTIONAL refinement (two sequentially-seeded campaigns), never a requirement; recorded as the owners
   direction: no layers.
Investigation items: P8a pucker-hunting demo campaign; P8b the diagonal-consistency term (owner
decision pending); P8c the Tritonia-law rows kind + the segmentizing genes; P8d the GUI surfacing.
Also recorded 2026-10-25: three writing-hygiene incidents this session (two chat-prose pastes into
config.py/12_RESEARCH_BASIS tails; one eaten section header twice) - all caught and repaired same-turn;
lesson: NEVER anchor an edit on a section HEADER alone; re-run section-header greps after every
doc-structure edit (the 13.6/13.7/14 header greps) and byte-check tails after appends.

## 2026-10-25 (later) - S1a driver pass: oracle decision record + the owner's over-constraint remark (append-only pointer)

The owner directed an oracle decision pass for the typology-completion repair (briefs, per-config
parameters, driver classes). The complete oracle output is preserved verbatim in
`docs/research/typologies/S1A_DRIVER_PASS_ORACLE_FINAL_2026-10-25.md` (provenance header + the
full decision tables, brief YAML texts, derivation hunks, validation plan, risks ledger); the
applied state is documented in `docs/BRIEF_AND_SCORING_GUIDE_2026-10-25.md` + the research basis
S16.9 pointer + the smoke-matrix evidence addendum. Decisions applied: brief-driven driver classes
({hifi_90x60, organic_rollback, lecleach_rollback} x {1in, 14in, 2in}, all f0 + objective v3);
biradial seed L 195 + closure-aware derivation (rm = max(K-law d/2, r0 + tan(a)L), the ONE
owner-directed widened_to_closure exception to clamp-only — dated in config.py, flagged per note,
test-pinned); the salmon demos reseeded (stop 150, x_amp -0.15 — the 180 deg cap-area asymptote
was crossed at the shipped seed) + lecleach eps 0.20 onto its own family brief; C4 catalog landed.
**Owner remark on record:** the owner believes some min/max parameters may still be OVER-CONSTRAINING
the designs — deliberately deferred to a later round (not acted on; the landed bounds are the
oracle's measured decisions). Anyone revisiting bounds must start from the oracle doc S1/S5 tables
and re-measure, not widen by hand.

## 2026-10-25  orchestrator (GUI param-reference / typology-sandbox pass)  CONTRACT GAP: there is no parameter reference — GUI knob tooltips have no source, and the three typology vocabularies are unjoined

**Status: PROPOSAL ONLY.** Nothing was started; no code, config, bound, or frozen file was touched. Owner directive: record it, do not implement it. Filed as `docs/NEXT_DEV_PRIORITIES.md` **P9** and mirrored in `docs/ISSUES.md`.

**What I was doing:** scoping three owner GUI asks that arrived together — (a) hover descriptions of every parameter on the Run page and the Typologies page, (b) a clickable per-typology sandbox page with manually draggable knobs, live H/V wall section + live 3D, parameter name beside each slider, editable min/max on both sides, and "save as this typology's default min/max", (c) one findable source of truth for typology → design → formula → parameter → min/max → design characteristic → the code that implements it.

**What happened (all verified this pass):**

1. **No geometry-knob description layer exists anywhere.** `gui/static/glossary.js` defines objective/metric terms only; it contains **zero** geometry-knob entries. `gui/static/app.js` carries labels/hints for the brief fields only (`coverage_h/v_deg`, `band_*`, `envelope.*`, `driver.exit_radius_mm`, `driver.exit_angle_deg`, `throat_angle_policy`). The only accurate parameter prose in the tree lives in **code docstrings** (`design/generators/profiles.py`, `grid.py`, `registry.py`) and in the research docs. So ask (a) has no existing source to render — the copy must be authored once and then owned.

2. **Three typology vocabularies, no join.** 4 mesher families (`design/families.py` `FAMILY_KEYS`), 11 generator types (`design/generators/registry.py` `TYPES`), 36 catalog ids (`examples/catalog.yaml`, counted this pass). The GUI's Typologies page speaks catalog ids; the code speaks families/generator types; nothing maps between them. `docs/CODE_MAP.md` maps modules, not *typologies*, so neither a user nor an agent can get from "salmon_elliptical" to the code that builds it without reading four files.

3. **Knob names are overloaded, so a per-name reference would emit WRONG tooltips.** Verified overloads: `n` (OSSE superellipse termination exponent vs biradial flare-rate exponent, claim 14 `[2,8]`); `q` (OSSE termination saturation ≈0.995 vs R-OSSE blend exponent 1.0); `a_deg` (OSSE coverage half-angle vs biradial initial-wall half-angle, which has its own default 25 in `registry.py`, vs QTW half-dispersion angle); `T`; and `stop_deg` vs `max_wall_deg` — `registry.py:37-38` already records, from the 2026-10-25 R9 audit, that `spherical_salmon` uses `{p}_max_wall_deg` and **not** `{p}_stop_deg`. Any reference keyed on knob name alone is unsafe; it must be keyed on `(catalog typology, knob)`.

4. **One open doc/code mismatch, not to be resolved by a lane.** `docs/plan/12_RESEARCH_BASIS.md:158` states the superellipse cross-section `exponent` default as **2.0**; `registry.DEFAULT_KNOBS["mouth_exponent"]` is **4.0** and the shipped configs use 4.0. `families.py` only imposes the hard `[2,16]` limit. No source wins on its own.

5. **The bounds question is already load-bearing elsewhere.** `examples/typologies/*.yaml` `bounds:` are what the run page's "parameter limits" bars display, W8 exists precisely because those boxes bind designs at their ceiling, and this file already records the owner's remark that some min/max values may still be over-constraining. Ask (b)'s "save as default min/max" therefore edits a surface the search depends on, not a cosmetic slider range.

6. **Observed GUI defect, exact anchor:** on the search time-lapse page the `3D` checkbox renders **checked** while the canvas prints `3D off — flip the 3D toggle above.` Either the control's visual state is not the state the render path reads, or the render fails and the off-state placeholder is reused instead of an error state. Recorded as a defect (not diagnosed — the code-map lane was still running).

**What I tried (analysis only, no writes):** designed the reference as an **annotation layer over the existing authorities** rather than a new table of numbers, because a hand-written master table would become a fourth stale copy and would collide with `AGENTS.md` line 29 ("Every horn number is a YAML default in `examples/` — hardcoded horn numbers are bugs"):
- hard limits read from `families.KeySpec.lo/.hi` (which `families.py:12-13` defines as schema limits only);
- defaults read from `registry.DEFAULT_KNOBS`;
- bounds read from `examples/typologies/*.yaml`;
- prose/formulas derived from the existing docstrings and dossiers, never newly invented (hard rule 3);
- the doc (`tools/gen_param_reference.py` → `docs/reference/PARAMETERS.md`, `TYPOLOGIES.md`) **generated**, with symbol-anchored code refs;
- a FAIL-not-warn drift test so metadata cannot silently diverge from `DEFAULT_KNOBS`, `KeySpec`, the catalog, or the code symbols.
Proposed precedence for the sandbox sliders: hard `KeySpec` clamp (always wins) → `examples/typologies/*.yaml` bounds → a user-saved override **outside** `examples/` → session tweak.

**What I need decided:**

1. **Package location.** `hornlab_search/design/params/` (next to the code it annotates; one copy for GUI + docs + tests) vs under `gui/` (import-light, but the GUI would own design facts). I recommend `design/params/` with an import-light `__init__` (no mesher/numpy/search imports, never raises on an unknown typology or knob).
2. **What "save as default min/max" is allowed to write.** Two very different things: (i) a **non-authoritative personal preference** in a user-scope file that only the sandbox respects, or (ii) an **owner-gated edit to `examples/typologies/*.yaml`**. Hard rule 3 and the "horn numbers are YAML defaults" rule point at (ii) requiring your explicit sign-off and per-config measurement under W8 — never a GUI side effect. Please rule on which, and if (ii), the approval path.
3. **Does the sandbox render designs the search would reject?** If a user drags a knob outside the brief envelope, does the sandbox refuse, or render with a visible "outside envelope" marker? The run page already has established at-limit language (red marker = pressed against a limit); the sandbox should reuse it rather than invent a second vocabulary.
4. **Which `exponent` default is canonical** (2.0 prose vs 4.0 shipped) — needed before that knob can carry a tooltip that states a default.
5. **Scope confirmation.** I did not enter W8, did not touch any bound, and did not open the frozen plan. If P9 should also produce the generated reference doc in the same pass as the GUI tooltips, say so; otherwise the doc is the cheap first slice and the GUI consumes it afterwards.




## 2026-10-26  task-05  runtime cuda_oom: beat_cuda CUDA out of memory
What happened: RuntimeError('Out of GPU memory trying to allocate 660.150 MiB\nEffective GPU memory usage: 100.00% (7.996 GiB/7.996 GiB)\nMemory pool usage: 15.965 GiB (15.969 GiB reserved)\n') on C:\Users\hunte\AppData\Local\Temp\opencode\pass40\rungs\mesh_635\mesh.msh (n_triangles=18236, n_dof=None, quadrants=1)
What it means: the dof cap in TOOLCHAIN.md / the YAML is wrong for this GPU state (or a stale Julia host held VRAM; run solve.worker.clear_stale_hosts and re-test from a clean state before changing the cap, AGENTS.md hygiene rule 7).
(Appended automatically by hornlab_search.solve.base.note_failure_for_senior.)

## 2026-10-26  task-05  runtime cuda_oom: beat_cuda CUDA out of memory
What happened: RuntimeError('Out of GPU memory trying to allocate 631.512 MiB\nEffective GPU memory usage: 100.00% (7.996 GiB/7.996 GiB)\nMemory pool usage: 15.889 GiB (15.906 GiB reserved)\n') on C:\Users\hunte\AppData\Local\Temp\opencode\pass40\rungs\10k\mesh_500\mesh.msh (n_triangles=17832, n_dof=None, quadrants=1)
What it means: the dof cap in TOOLCHAIN.md / the YAML is wrong for this GPU state (or a stale Julia host held VRAM; run solve.worker.clear_stale_hosts and re-test from a clean state before changing the cap, AGENTS.md hygiene rule 7).
(Appended automatically by hornlab_search.solve.base.note_failure_for_senior.)

## 2026-10-26 objective v3 amendment (Phase 0 item 2B, impl-code2)
objective v3 amendment 2026-10-26: optional per-plane f0_v_hz, owner-directed. `target.f0_v_hz` (appended after `f0_hz`; Target stays positional) masks the vertical coverage error to f >= f0_v_hz while the horizontal error keeps f >= f0_hz; cov is the sum of the two masked means (freq_weights restricted per mask). `dislope` keeps the H/f0 mask. Absent = the pre-amendment expression verbatim, bit-identical (config_sha / seed hash / solve-spec hash / J pinned). Validation refuses f0_v_hz < f0_hz or > band_hi_hz with a message naming target.f0_v_hz. `docs/plan/01_CONTRACTS.md` is frozen and was not edited.

## 2026-10-26  campaign-bounds audit (orchestrator)  campaign search boxes are narrow by construction; owner flags wider over-constraint
What I was doing: reviewing the 23 campaign cells authored by the BRIEFS lane against the handoff's own
PASS gate ("mouth within 10 % of the brief's K-law mouth"), to answer the owner's question of whether
the boxes leave the solver enough room.

What happened (measured by reading all 23 configs in examples/typologies/campaign_2026-10-26/):

| cell | searched dims | pinned | narrowest searched windows (relative width) |
|---|---:|---:|---|
| b1w__biradial_keele | 7 | 0 | v_rm 4 %, h_rm 4 %, L 5 %, h_a 11 % |
| b2w__hyb_osse_h_hypex_v | 5 | 0 | v_rm 4 %, h_a 14 %, L 16 % |
| b3a__lecleach_rollback | 3 | 0 | g_T 2 %, g_fc 16 %, g_stop 20 % |
| native__lecleach_rollback | 3 | 0 | g_fc 18 %, g_stop 25 %, g_T 40 % |
| b1t__rosse_morph | 17 | 3 | morph_width 7 %, morph_height 6 %, aspect 9 %, R 10 % |
| b1t__lecleach_iwata_ar | 5 | 0 | g_ar_m 12 %, g_T 17 %, g_fc 17 % |
| b3a__ath_core_14in | 15 | 5 | q 1 %, morph_w/h 7 %, a 12 % |

Across all 23 cells: 3-17 searched dimensions, 0-6 pinned, and many narrowest windows sit at 2-12 %
relative width. Cause: the 10 % K-law PASS criterion forces the mouth knobs to ~+/-10 %, because
mouth ~ K/fc (rows) and mouth ~ f(R) (R-OSSE). The narrow bounds are a consequence of the acceptance
gate, not of the lane improvising. Structural constraints (cannot widen without breaking the brief):
driver pin r0 18.0; the envelope; the 10 % gate; morph_target pinned (categorical gene, measured
15.8 % flip rate). Discretionary constraints worth flagging: morph_width/height at 5-7 % means the
Morph A/B can barely morph, so it may UNDERSTATE Morph's value; 3-dim JMLC cells with g_T at 2 %
effectively fix T; biradial/hypex rm at 4-5 % means those cells tune angles/depth only.
Why narrowing was defensible: the audit lanes measured heavy invalidity outside these windows
(salmon_x_signed 24-41 % envelope refusals even inside recommended boxes; biradial closure guard;
saddle 22.7 s/candidate). Wider boxes mostly buy invalid candidates.
What decides it: the Step-5 LHS invalid-% per cell (in production at time of writing). ~0-10 % invalid
means widening is affordable; 25-40 % means the window is justified.
Consequence for interpretation: results read as "best each family achieves inside a buildable envelope
near the K-law mouth", not "what the family can do". Cross-family J spreads will be small and
comparable to seed noise, which makes the >=3-seed / pooled-variance rule load-bearing before any
"family A beats B" claim.

Owner's broader observation (recorded as stated): through their own testing, a lot of the CURRENT
minimum/maximum parameter values in the shipped configs are already somewhat over-constrained and
have prevented the solver from finding more. This campaign inherits that tendency, and its narrow
boxes make it visible.

What I tried: nothing changed. The BRIEFS lane was still running; by owner instruction no changes were
sent to it and no file of its was edited.

What I need decided:
1. After the smoke night: an explicit over-constraint audit of the shipped KeySpec/bounds (which lo/hi
   are physical vs arbitrary), using per-cell LHS invalid-% as the widening evidence; widening stays
   owner-gated per the plan's rule ("never widen a box to make results look good").
2. Whether to add a small EXPLORATION set (wide boxes, no 10 % PASS gate, excluded from the per-brief
   comparison leaderboards) instead of loosening the 23 comparison cells.
3. Whether the 10 % K-law gate should itself become a per-cell knob (10 % for comparison cells,
   ~25 % for exploration cells), so the PASS criterion and the bounds cannot drift apart again.

(Uncommitted at time of writing; append-only block, stage with the next docs commit that touches this file.)

## 2026-10-26 senior pass learnings
See docs/research/LEARNINGS_2026-10-26.md (Ath crease mechanism, over-constrained boxes, per-type scoring, driver realism, fused ceiling). Build on it rather than re-deriving.

## 2026-10-27 objective v4 implementation (orchestrator)
Files outside the usual ownership touched by the owner-directed v4 pass: `hornlab_search/metrics/diagonal.py` (new; 45/135 deg beamwidths from the balloon, pure numpy/scipy), `hornlab_search/config.py` (`_validate_objective_block` accepts v4, `Config.objective_params`, penalty-ordering refusal at load), `hornlab_search/search/evaluate.py` (dispatch table gains 4; scorers take the validated `V4Params`), `hornlab_search/objective/versions.py`. `tests/test_dataset_record.py` and `tests/test_config.py` each had one assertion updated because their subject changed (4 is now a supported version; `objective_params` is optional like `grid`); no tolerance loosened. v1-v3 behaviour and config hashes are unchanged.

## 2026-10-27 (late) owner concern: do the sims behave like a built horn? (orchestrator, append-only)
Owner: "I don't want to be running these simulations if it isn't going to behave like it would if we built one and tested it." Investigation is queued as **P12** in `docs/NEXT_DEV_PRIORITIES.md` (read it first). Summary for the senior pass:
- **Loading is weighted only on b3bt/b3bw/native_lecleach** (0.5, z_min 0.7). The J 1.31 best horn (`b3a__rosse_morph`, b3a brief, load weight 0) has Re z_throat 0.04-0.12 below ~830 Hz and only fully loads near 3 kHz, with excellent-looking polars from 500 Hz up. `load_term` is a whole-band mean (diluted) and the screen grid starts at 500 Hz.
- **Ideal source:** `solve/beat.py` drives unit normal acceleration on tag 2 and normalises polars to on-axis; no driver model, so level/efficiency/excursion/cutoff peaks of a real compression driver are not modelled and poor loading is invisible to the pattern terms.
- **Scoring generosity (v4 as shipped):** cov is `err^2/100` with tolerances 2.0/4.5 (about 14/21 deg RMS per unit); cov masked below f0 for class A.
- **Asks of the senior pass:** (1) review whether an ideal-source BEM is an adequate predictor for these horns or whether a driver/throat model is required before further campaigns; (2) pick a measured reference horn to validate against (polars, DI, throat impedance); (3) approve the loading-on / stricter-cov re-score (P12a, no new solves); (4) decide whether to gate further campaign nights on that.
- Nothing in scoring was changed for this note; the v4 nights and the queued ripple/ridge night run on the existing v4 scoring.

### 2026-10-27 (evening) P12 research result (append)
Outside research is in `docs/research/SIM_VS_REAL_HORN_2026-10-27.md` and `docs/plan/12_RESEARCH_BASIS.md` section 17: ideal-source BEM is a sound relative tool for pattern shape above cutoff, not for level/loading/distortion. Ranked actions are in `docs/NEXT_DEV_PRIORITIES.md` P12. Decision requested from the senior pass: approve P12a (free re-score with loading ON + stricter cov), the lumped-driver-over-BEM-throat-impedance add, and which published measured horn to validate against. The ripple/ridge night was launched 2026-10-27 17:23 on the existing v4 scoring at the owner's direction.

## 2026-10-29 mini multiple-entry horn research pass (orchestrator, append-only)
Dossier: `docs/research/typologies/MINI_MEH_RESEARCH_2026-10-29.md` (s8 corrections table). Three corrections touch files
this pass does not own; nothing in them was edited:
1. `docs/plan/12_RESEARCH_BASIS.md` s3/s9 and `docs/plan/04_TASK_DESIGN_MESH.md:289` (frozen) say the mesher already has
   the MEH geometry path (tags 8-11). Verified 2026-10-29 at mesher a833a7e: tag NAMES only (8-12; 10/11 in
   `SOURCE_TAGS`); no builder, and the mesher README says it ships no builders for slots, ports, drivers or cabinets.
   MEH geometry needs our CAD -> STEP route with several driven labels, or a new builder.
2. `docs/DRIVER_MODEL.md:42` cites "Boundary Lab issue #78: 10-20 % low-frequency error". The source is
   timini/horn-simulation issue #78 ("Evaluation: JWSound/boundary-lab compared to horn-simulation ..."; BL's own #78
   is a 404); it says Mms - Mmd is "of order 10 to 20 percent of the mass term". Suggested edit: "(timini/horn-simulation
   issue #78, evaluating Boundary Lab: Mms - Mmd is of order 10-20 % of the mass term)". The Mmd rule itself stands.
3. `docs/BOUNDARY_LAB_0.5_RESEARCH.md` s4 / `docs/research/boundary_lab_0.5/bl_inventory.md`: "named assemblies require
   symmetry Off" is a generator-plugin limit; a coupled multi-region BL project runs with symmetry `xy`
   (`examples/Multi_region_SAWMOD`, verified). Suggested: add that sentence where the limit is quoted.
Also for the senior pass: the hornlab-beat-bem Python package refuses more than one source tag (`config.py:462`) while
its engine already solves several channels on one factorization; an opt-in fork change (multi-tag + per-tag
impedance matrix) is MEH seed MEH-3. MEH implementation stays owner-deferred.
## 2026-10-31 staged search A/B (collaborator Mac)
What happened: implemented the staged-search recommendation as an equal-budget protocol
(macro 20 → shape 20 → polish 20 vs joint 60) on crease__core_law, with
`tools/run_staged_search.py` chaining stages from `best.json`. Offline suite green.
Synthetic coupled landscape: staged+polish wins (J 0.100 vs 0.302). Acoustic GPU A/B could
not run here (no CUDA / no project venv). Decision recorded in
`docs/evidence/STAGED_SEARCH_AB_2026-10-31.md`: keep the tools/ harness; do not promote into
`hornlab_search/search/` until the CUDA-box run; term normalisation remains higher leverage.
What I need decided: nothing blocking — GPU-box owner should run
`tools/run_staged_search.py --out runs/staged_ab_2026-10-31 --both` when free and paste
COMPARE.md into the evidence doc.

## 2026-11-04 throughput packet (branch ccr-80a29f93-dxnmdm): cross-owner files touched
What happened: opt-in throughput work (profiling, mesh prefetch, frequency-batch knob, curvature meshing, bench
tools). Files outside their usual owner, all additive and default-off: `hornlab_search/search/evaluate.py` (08;
stage-timer hooks, `prefetch_depth`, `prefetch_candidate`), `search/cma.py` + `search/cma_me.py` (08; pipeline
hooks, `run.json.pipeline_prefetch` only when enabled), new `search/pipeline.py` (08), `mesh/build.py` +
`mesh/step_build.py` + new `mesh/prefetch.py` (04; one handoff lookup, `sizing_options`), `types.py` (03;
`MeshSpec.curvature_npts`, hash input unchanged when 0), `config.py` (03; `search.pipeline_prefetch`,
`mesh.curvature_npts`, both validated, default 0), `solve/beat.py` (05; `freq_batch_size`, `frequency_groups`),
new `profiling.py`, `tools/bench/*` (legacy scripts: guarded host kill + opt-in fused/symmetry flags).
What I need decided: (1) WP2 relies on the real mesher tolerating a non-main thread; confirm on the GPU box
(RUNBOOK step B) before anyone turns it on for a campaign. (2) Whether `pipeline_prefetch` / `curvature_npts` /
`HORNLAB_FREQ_BATCH_SIZE` should get GUI/brief plumbing after they pass their gates. (3) WP1 needs a fork branch
(`docs/throughput/WP1_FUSED_IDENTITY_CACHE_PATCH.md`); its source lines are unverified.

## 2026-11-06  ab-bl  Boundary Lab A/B check: cross-owner edits and open questions
What I did: new package `hornlab_search/compare/` (A/B check of one design against Boundary Lab: handoff export, high-res reference
solve, BL import, compare, report, `demo --fake`), tests `tests/test_compare_ab_*.py`, owner guide `docs/ab/BOUNDARY_LAB_AB.md`.
Files outside my usual paths, additive and default-off: `hornlab_search/cli.py` (08/03; one `ab-bl` subparser built by
`compare/cli.py::add_arguments` + one dispatch branch; no existing command changed), `docs/INDEX.md`, `docs/CODE_MAP.md`.
What I need decided: (1) who owns `hornlab_search/compare/**` and `tests/test_compare_ab_*.py` (orchestrator table). (2) The default
tolerances (`compare/analysis.py::Tolerances`) are starting points; confirm or replace after the first real agreement run.
(3) Boundary Lab's `pyproject` at `15f9a89` pins BEAT Engine 0.7.0 while `docs/BOUNDARY_LAB_0.5_RESEARCH.md` recorded 0.6.0: the
friend's actual BL/BEAT versions must be written into the first evidence document. (4) Nothing here was run against a real BL or
a GPU; the generated `.blab.json` opening untouched in the BL GUI is inferred, not verified.
## 2026-10-29  orchestration  CPU second solve lane: hardening pass, sign-off requested
What I was doing: hardening/research review of the proposal to run a second `search` on `beat_cpu` beside the GPU lane, before any code or GPU work (owner instruction: no heavy testing).
What happened (read-only): the physics seam is fine (`evaluate()` pure; `SolveSpec.backend` already in the cache hash; CPU/GPU hosts are distinct by Julia project), but the job-hygiene layer is machine-wide. Concrete findings:
1. lane identity is cleanest by the worker host's `--dir` registry directory, not by parsing the key JSON;
2. `--backend beat_cpu` on a `cuda_fused: true` config fails in `BeatBackend.__init__` because the CLI override runs after config validation;
3. `beat_cpu` is unprovisioned right now (fingerprint drift), and this recurs after a pinned-solver change;
4. campaign after-job hygiene plus `gpu-clean`/the night runner kill every project Julia, so a live CPU lane needs a marker;
5. `beat_cpu` makes one multi-frequency call, so there is no mid-call cancel;
6. a `julia_threads` knob must reach both `warm_up` and `SolveConfig` or a second host appears silently.
What I tried: nothing changed; no GPU, no solve, no mesher, no pytest, no provisioning, no push. Findings written to `docs/research/CPU_SECOND_LANE_HARDENING_2026-10-28.md` and recorded in INDEX/CONTINUITY/NEXT_DEV_PRIORITIES/ISSUES.
What I need decided: the 8 questions in the doc section 12 - target topology (recommended: shared `runs/`, separate cache/dataset; separate runs folders as fallback); whether "one GPU solve at a time" may be amended to permit one CUDA solve + one CPU lane; registry-dir lane identity + "unknown host => never kill"; `solve.julia_threads` kept out of the solve hash; the `.cpu.lane.lock` marker; the H2 `cuda_fused` fix; a separate dataset root for Phases 1-2; and the Phase-2 measurement gates (dual-lane smoke + per-lane evals/hour; checkpoint/benchmark runs stay exclusive).

## 2026-11-12  lane L3  scoring truth: v6-vs-v7 re-score of the live dataset, driver readiness audit
What I did (CPU only; no GPU, no solve, no selftest; `dataset/` read-only): new
`tools/rescore/rescore_v6_v7.py` (offline re-score of stored metric arrays via
`gate_audit.parse_stored_row`, v6 = `native_lecleach_1200_1in_v6`, v7 = the class-matched hardened
briefs), new `tools/rescore/driver_check.py` (report-only driver-file readiness), evidence
`docs/evidence/RESCORE_V6_V7_2026-11-12.md`, research
`docs/research/LOADING_OBJECTIVES_RECONCILED_2026-11.md`, tests `tests/test_tools_rescore_v6_v7.py`.
Scored 22,928 stored rows: class A tau 0.322 (top-20 overlap 2/20), B tau 0.280 (0/20), C tau 0.084
(5/20); top-20-union tau is negative in every class.
What I found (each needs an owner call, nothing blocking):
1. **Only one v6 brief exists** (class-B Le Cleac'h), so the class-A/C v6 columns score those
   populations with the Le Cleac'h scorer. Do we write v6 A/C briefs, or declare v6 class-B-only?
2. **Shape gates collapse on the loading/low-reach populations**: unique-design H passes are
   2/3,563 (B) and 6/1,596 (C) over their own targets (A: 2,436/17,182). Not a scoring bug - it is
   what the stored targets ask for - but it means "pass_all" is essentially empty outside class A.
3. **Predicted-vs-published driver sensitivity cannot be checked from the dataset**: `drive()` needs
   `meta['physical_tag_areas_m2']`; stored single-channel rows have none, and the only rows with
   `tag_areas_m2` are two-channel MEH network solves where single-piston `drive()` does not apply.
   Follow-up (P0 item 8): run it in a verify run dir where `run.json` + `designs/*/mesh.msh` supply
   the real tag areas. Driver readiness itself: 19 files, 14 with dry `mmd_g`, 19 with a source URL
   and a published sensitivity, 0 unloadable; 3 MEH compression files carry no Mmd by design (C7
   volume-velocity source), 2 P12 cones are Mms-only (bc_10mbx64, bc_8mbx51).
4. **`dataset/` is live**: it appended rows during the night (shard-0054), so the re-score is a
   snapshot; re-running the tool includes newer rows (method unchanged). The sweep's own counters
   reconcile against the reconciliation table in the evidence doc.


## 2026-11-12  task-05  runtime cuda_oom: beat_cuda CUDA out of memory
What happened: RuntimeError('Out of GPU memory trying to allocate 188.794 MiB\nEffective GPU memory usage: 100.00% (7.996 GiB/7.996 GiB)\nMemory pool usage: 7.090 GiB (7.281 GiB reserved)\n') on C:\Users\hunte\Hrns\hornlab-search\runs\elites_20261030_core_law\designs\0ae06187dc7d\mesh.msh (n_triangles=13637, n_dof=7035, quadrants=1)
What it means: the dof cap in TOOLCHAIN.md / the YAML is wrong for this GPU state (or a stale Julia host held VRAM; run solve.worker.clear_stale_hosts and re-test from a clean state before changing the cap, AGENTS.md hygiene rule 7).
(Appended automatically by hornlab_search.solve.base.note_failure_for_senior.)

## 2026-11-12  task-05  runtime cuda_oom: beat_cuda CUDA out of memory
What happened: RuntimeError('Out of GPU memory trying to allocate 188.794 MiB\nEffective GPU memory usage: 100.00% (7.996 GiB/7.996 GiB)\nMemory pool usage: 7.090 GiB (7.281 GiB reserved)\n') on C:\Users\hunte\Hrns\hornlab-search\runs\elites_20261030_core_law\designs\0ae06187dc7d\mesh.msh (n_triangles=13637, n_dof=7035, quadrants=1)
What it means: the dof cap in TOOLCHAIN.md / the YAML is wrong for this GPU state (or a stale Julia host held VRAM; run solve.worker.clear_stale_hosts and re-test from a clean state before changing the cap, AGENTS.md hygiene rule 7).
(Appended automatically by hornlab_search.solve.base.note_failure_for_senior.)

## 2026-11-12 group-B (day/B-search-features) - PARAMETERS.md is generator-owned, day-B section is hand-maintained
What happened: the plan (group B, task list) has workers document the new day-B search keys in docs/reference/PARAMETERS.md, but the file is fully generated by tools/gen_param_catalog.py from hornlab_search/design/params and covers only design KNOBS - no search/brief keys.
What was done: a hand-maintained section "Search-config keys (day 2026-11-12, group B)" was APPENDED at the end of the file, clearly delimited with a comment block telling the next generator run to fold these into tools/gen_param_catalog.py.
What it means: a regeneration of the catalog overwrites/replaces the generated part; the appended section survives as plain trailing text but should be moved into the generator (or into a separate search-keys reference) to stay canonical. tools/ is not owned by group B, so this is left to the owner.

## 2026-11-12  test-suite efficiency (senior pass, PROPOSAL) - docs/research/TEST_SUITE_EFFICIENCY_2026-11-12.md
What was measured: local offline suite 2706 tests / 588.3 s (~10 min); CI test step 352.8 s (~5.9 min, ~8 min end-to-end); 2026-11-12 churn 122 CI runs (85 push + 37 pull_request) = 824 run-minutes; 24 tests >=5 s carry 51% of suite time (unmarked STEP/export, GUI-preview, bassbox, report_html, campaign-CLI, prefetch tests).
What it means: the tests are healthy; the execution topology is wasteful - dual push+pull_request triggers (2 runs per commit), no pip cache, docs-only commits re-running the full suite (push rule + merge-time docs commits), orchestrator full-suite-per-branch duplicating CI, unmarked heavy integration tests, branch protection off (PR #38 merged red, cost two fix PRs ~40 min).
Proposals (owner decides; nothing applied): R1 single trigger (pull_request + push: main only, ~50-60% fewer runs); R2 setup-python cache: pip; R3 docs-only fast CI lane (paths-ignore on the full job + a docs job running gen_param_catalog --check + test_param_catalog/test_config, ~1 min vs ~8); R4 mark the measured heavy tests 'slow' with a nightly lane (keeps all coverage); R5 CI as merge gate, local full suite only for shared-core changes; R6 required checks on main; R7 optional pytest-xdist; R8 GPU smoke (~10 min) vs full checkpoint ladder (GPU tests are NOT the CI cost: 4 marked, all deselected in CI).
Expected at equal coverage: ~130-150 CI minutes/day vs 824 today; local merge verification ~10-15 min vs ~30.
Where: docs/research/TEST_SUITE_EFFICIENCY_2026-11-12.md (carries exact workflow diffs and the top-25 junit table).
## 2026-11-12 GUI display-accuracy fixes (owner-approved scope) + full deferred inventory
Author: orchestrator session. Context: two-lane day-queue continuation running (GPU g1b tail on runs/20261030T170642Z-screen-fbab4f, CPU c1b/c2b verifies); GUI restarted ONCE after these edits (safe: serve() teardown is socket-only; GUI jobs are CREATE_NEW_PROCESS_GROUP and outlive it; GUI never touches locks/hosts/dataset).

IMPLEMENTED NOW (data flow only, no solver/queue code touched):
1. Queue log pick by MTIME not name (gui/data.py status()): lexicographic pick chose queue_v5_continue_2026-10-29.log over every current night ('v'>'g'/'c'). Now `queues` = newest 5 by mtime; compat `queue_log` = newest; UI renders the newest TWO (one per lane). app.js: queuesBlockHtml/newestQueue, Status "#st-queues" + Home cards, running step shows LIVE elapsed.
2. Session-aware progress (data.py run_progress/cma contract): a resumed run's --budget 117 vs 894+ lifetime rows produced "894/117 (100%) over budget" red + eta=None. Now: session = rows at/after the last run.json "resumes" timestamp; payload `session {n,budget,resumed,n_resumes,started}`, `rate_per_h` = session rate (the old last-40-row window spanned the 12-day crash gap: reported 19/h vs real 76/h), `eta_min` = session-left/session-rate, `failures_session`, `session_best_j`; run_summary memo stamp now includes run.json stamp (a finished resume rewrites run.json while ndjson goes quiet). UI: "11 / 117 this session (9%) · resumed x3 · 894 rows lifetime", Failures kpi shows session count with lifetime in title.
3. current_run no longer scans only [:30] dirs (data.py): the newest-named 30 dirs are what a night queue is CREATING; the resumed (older-named) run it appends to fell off the scan and Home/Status would blank mid-queue (~5 new dirs, measured rank 26/425).
4. CPU second lane now visible (data.py status()+ app.js "CPU lane" cards): reads runs/.cpu.lane.lock (gpulock.lane_lock_path), resolves the night from the lock command ("night <name>"), reads runs/overnight/queue_<night>.log open START step -> exact running job id/target (--top N or --designs hash count) and --run id; progress counts rows at/after the job's start in `runs/<id>/verify/search.ndjson` (verify files accumulate prior jobs' rows; two ts shapes UTC-Z vs local-no-Z unified by _parse_wall_ts). CPU hosts counted from runs/lanes/<lane>/workers registries (live vs stale): Status "Solver hosts" now shows "GPU x · CPU y · z stale" instead of an unlabeled julia-proc count.
5. Tests: tests/test_gui.py / test_gui_views_l2.py / test_gui_discovery.py + home/progressive/server_warm/freq_range/auto_backend all pass (GUI session accounting is additive: never-resumed runs reproduce today's numbers bit-for-bit).

DEFERRED (recorded so they are not missed; owner declined for now, no GPU-kill work while solving):
a. Runs page: default sort by LAST ACTIVITY (rows[-created_utc]) not started-date - the live resumed run sits ~#26 as "13d ago"; pulsing LIVE cell; resumed-run session badge; EVALS column as "n_this_session+n_lifetime".
b. Runs page: surface `runs/<id>/verify/search.ndjson` as an additive sub-row/detail block (verify outputs are structurally invisible to list_runs/run_detail, data.py:140,512; also hides runs/elites_20261030_hypex).
c. J-version banner (app.js:1909-1933, J_VERSION_BANNER, pinned by tests/test_gui_views_l2.py:199): reword as role=note with per-version counts (v1 x228 ... v7 x27) + a version filter chip; NOT an error - the table is already correctly grouped and label-led J vN. Update the pinning test with the string change.
d. Watchdog pane: stale (Oct-23 content) - remove from status() payload + render, or make it recency-gated.
e. Kill run / Stop (app.js stopRegionHtml/toolbarPillHtml, jobs.stop_external taskkill /T): put behind a typed-confirm and out of the always-visible sidebar; NOT TOUCHED this round per owner (GPU solve is live; kill affordance stays exactly as it was).
f. Queue history selector (choose any past night's queue log from `queues` list, not just newest two).
g. CPU-lane generality: activity detection is verify-specific (verify --run argv). A CPU-lane `search` job writes runs/<id>/search.ndjson and would need lane-aware current-run attribution (e.g., tag rows by lane/worker dir already present on ndjson rows since L1.5).
h. Rate smoothing: session rate = rows[0]->rows[-1] span; a long failure burst skews it; consider EWMA over the last N session rows if it reads wrong on real data.
i. Home "Loading leaderboard..." latency (/api/leaders) unchanged this round; consider a cached/snapshot path later.

## 2026-11-12 (14:05) GUI hardening pass 2 - A+B+C landed; deferred list statuses
Follow-up to the 2026-11-12 GUI entry above. Repo state re-verified first: GUI relaunched by owner 13:45, GPU g1b at session 51/117, c2b verify on fbab4f, 425 run dirs, 25+ runs carry verify/ subdirs. All A+B+C items below LANDED, gated (compileall, node --check, node L2 guard "L2 GUARD OK", 96 offline GUI tests), and verified against the LIVE API after exactly one GUI restart:
- A1 EVALS session/lifetime split + resumed badge (run_summary: session_n/n_resumes/resumed from run.json "resumes"; EVALS cell "904 + sess 74", has_verify marker).
- A2 Run detail "Verify re-solves" block (verify summary rows + design-hash pairing; verified live on 377bbe: dJ = CPU-GPU within +-7e-05 J on the g0/c1 cross-check designs - the strongest backend-parity evidence so far; rows carry backend/lane since L1.5).
- A3 Runs default sort "Recently active" + pulsing LIVE cell (active = ndjson mtime < 120 s, recomputed on every call including cache hits; "date" sort still means started-date).
- B1 Banner: J_VERSION_BANNER reworded (role=note, .alert.info, per-version count chips via objectiveVersionCounts); pinned string in tests/test_gui_views_l2.py updated and the guard gained counts + active-sort + verifyBlockHtml expectations.
- B3 Version filter dropdown on Runs (All versions / J vN (count)).
- B2 CONFIRMED ALREADY DONE: the brief editor's objective-version selector has offered v1-v7 since commit 0751895 (2026-11-12 03:41) - WP-D1's selector part needs nothing; what remains of D1 is already covered by the grouped table + labels + filter.
- C1 Queue tabs on Status (newest 5 queue logs by mtime, selection persists across polls; Home shows the same block).
- C2 Watchdog pane REMOVED from status() payload + Status render (runs/overnight/watchdog.log content was Oct-23; the file is untouched).
- C3 CPU-lane generality: night-queued CPU `search` jobs resolve their run dir (--resume argv, else the job log's "output <dir>" line) and render session/rate/ETA like the GPU card; verify jobs keep the job-relative row count (verified live: c2b "3/10" as designs land). current_run skips runs whose last ndjson row is lane=cpu, so a concurrent CPU run can no longer hijack the GPU lock card.
- Deferred, still open by owner choice: Kill-run/Stop typed-confirm (touched NOTHING this pass - kill affordances byte-identical), WP-D2 gate display, D4 elites catalog page, W6 balloon port, P8d compose classes, P9 sandbox, leaderboard latency, rate smoothing beyond session bound.
- Note for the next agent: the two-lane live data now flows purely from artifacts (locks, queue logs, job logs, ndjson rows, verify subdirs); no new collection was added, no solver or queue code was touched; GUI restart after gui/* edits only (proven safe twice today).

## 2026-11-13 (~21:1xZ) — local-work / push audit: decisions requested (NO code changed)

Audit of "everything uncommitted that must reach GitHub", run read-only against
`C:/Users/hunte/Hrns/hornlab-search`. Snapshot: `HEAD == origin/main == adc1e15`, working tree clean
(`git status --porcelain=v1 -uall` empty). Everything in the canonical checkout is committed and
pushed, including `8f5ae9e` (home 80x60/700 brief+cells, S5 seed packs) and `adc1e15` (Elites 3D
thumbnails). Audit checks: `node --check hornlab_search/gui/static/app.js` -> exit 0;
`.venv\Scripts\python.exe -m pytest tests/test_gui_elites_ui.py tests/test_tools_analysis_seed_pack.py
-q -p no:cacheprovider` -> 49 passed, exit 0.

What remains OUTSIDE `main` is below. Owner answered "not sure" on all three decisions; nothing was
pushed, deleted, or ref-created by the auditor.

### 1) Commits reachable from no remote (only four)
Command: `git -C C:/Users/hunte/Hrns/hornlab-search log --oneline --branches --not --remotes`

| commit | branch | content | assessment |
|---|---|---|---|
| `bf7f003` | `backup/consolidation/T` | `docs/GUI_VERIFY_VIEW_PLAN_2026-11-12.md` (56,123 B) + `docs/INDEX.md` | Superseded: main's copy is 56,955 B (newer). Preserve only if the older plan wording is wanted. |
| `aa9011c` | `backup/consolidation/L1` | adds `.git-commit-msg-l3.txt` (28 lines, commit-message scratch) | No product content. |
| `1078cd2` | `feat/gui-integration` | merge of `79edc8d` (day-queue) into `6534a69`; subject: session-aware runs/status + verify re-solves + CPU-lane cards | Both parents are already ancestors of `main` (`git merge-base --is-ancestor 79edc8d main` and `6534a69 main` both true) -> merge topology only, no unique content found. |
| `65c03de` | `dev/fused-cuda-pin` | `TOOLCHAIN.md` + `pyproject.toml` pinning `hornlab-beat-bem` to a `file://` fused-cuda fork @ `fa99ee5` | Commit message: "DEV BRANCH ONLY - never main; GitHub hosting = owner action". Useless to others until the fork repo is hosted and the URL changed. |

Options: (a) leave all four local; (b) push an archive branch/ref pointing at the two worth keeping
(`git push origin bf7f003:refs/heads/archive/consolidation-T` style) after an explicit decision; (c)
prune after confirming (b) is not needed. Do NOT merge `65c03de` into main.

### 2) 57 local-only branch refs (no upstream)
Command: `git -C ... for-each-ref --format='%(refname:short)|%(upstream:short)' refs/heads`
53 of the 57 tips are already contained in `main` (only `backup/consolidation/L1`,
`backup/consolidation/T`, `feat/gui-integration`, `dev/fused-cuda-pin` are not). Groups:
`backup/consolidation/*` (28), `swarm/*` (9), `meh/*` (8), `feat/gui-*` (7), `pr/22`, `pr/23`,
`integ/pr17`, `consolidation/local-main-2026-11-12`, `backup/pre-consolidation-main`,
`dev/fused-cuda-pin`.
Options: leave as local history (cheap), or delete the 53 contained tips after a fresh
`git branch --merged main` audit. Pushing them all to GitHub is ref noise and not recommended.

Already on GitHub but not merged to main: `beta-fixes`, `docs/data-ga-plan-2026-11-12-v2`,
`swarm/F-2026-10-31`, `swarm/H-2026-10-31` (remote-only decision; no action needed to "not lose" them).

### 3) Orphaned stash-like commits (GC-eligible)
`git stash list` is empty, but `git fsck --lost-found` shows `WIP on <branch>` commits. Blob checks
against `main`:
- `f4bddb6` "WIP on feat/gui-elites" - app.js/app.css payload 676 insertions; blobs differ from main
  (`app.js` 706a700... vs 55e3c85...). Superseded by `c13ee3a`/`1e6b738`/`adc1e15`, but it is the only
  copy of that exact WIP state.
- `3bdb50e` "WIP on main: 79b6651" - `tools/analysis/bo_sensitivity.py` +1605; differs from main
  (c6df0e9... vs 2207eca...). Predates `c7dd6a3` (M2 sensitivity), so almost certainly an earlier draft.
- `1f6750d` "wip(swarm H): uncommitted lane work rescued" - `search/evaluate.py` differs from main;
  `dataset/record.py` identical.
- `0d3c8c1` "wip(swarm F): rescued untracked profiles" - `objective_v4.yaml` identical;
  `fused_cuda.yaml` and `objective_v5.yaml` differ from main.
- `e3081e3`, `2d445ab`, `08f849e` are byte-identical to main -> safe.
Rescue command shape if wanted (one archive ref, local or pushed):
`git branch archive/stash-snapshots-2026-11-13 f4bddb6` (repeat per commit), then push only if the
owner wants them public. Otherwise `git gc` eventually drops them; nothing else references them.

### 4) Home-level repo `C:/Users/hunte/Hrns` (owner: leave alone, log only)
State: 0 commits (`git rev-list --all --count` -> 0), branch `master`, **no `.gitignore`**, remote
`https://github.com/llevaachingada/Hrns.git` (exists, `git ls-remote origin` returns no refs),
30,123 untracked paths. 30,066 of them are under `oc-wt/` because each worktree's `.git` is a FILE, so
git recurses into 28 complete checkouts; `hornlab-search/` itself is one entry (nested repo).
The two refs `refs/codex/turn-diffs/checkpoints/...` are Codex undo checkpoints (trees, no commits).
RISK: any tool/agent that runs `git add -A` at the home root would stage the worktrees ~28x plus
`AppData/`, `forks/`, `consolidation-backup-*/`. Recommended (not done): add a `.gitignore`
(`oc-wt/`, `AppData/`, `hornlab-search/`, `forks/`, `consolidation-backup-*/`, `*.tar`) or delete the
`.git` directory; only if the owner wants a workspace archive should a curated subset be committed.

### 5) BO-on-main policy mismatch
An earlier CONTINUITY entry (2026-11-13 ~20:1x) says "BO/studies work goes to the local branch
`bo-study` (not pushed); core goes to main", but no `bo-study` branch exists (`git rev-parse --verify
bo-study` fails) and the BO commits are already public on `origin/main`: `6b41e0e`, `5fb0d5d`,
`9b798f5`, `c7dd6a3`, `d9493cb`, `44f1c69`. Rewriting published history is worse than accepting it.
Decision needed: (a) accept BO on main; (b) keep published commits, route only FUTURE BO/studies work
to a new local branch; (c) something else. The owner's words were "We can keep the Bayesian stuff in a
local fork, but everything else needs to go to main" (2026-11-13 ~14:19 local).

### 6) Small doc-rule gaps found
- `adc1e15` (pushed) touched `docs/CONTINUITY.md` but not `docs/ISSUES.md`; the push rule asks for both.
- `oc-wt/bo-study/CONTINUATION_SLICE_MAP_2026-11-13.md` is the only bo-study handoff doc not mirrored
  under `docs/research/bo_study/`; the other eight are identical to (or older than) the repo copies.
- `docs/INDEX.md`/`CODE_MAP.md` have no row for the new Elites 3D helpers (`_eliteProfileAxis`,
  `eliteHornGeometry`, `_eliteGLRender`); acceptable under the "new module" wording, noted for review.


## 2026-11-13 ~21:2xZ - L5.7 dataset re-pack still owed (orchestrator, night-report wrap)
- The dataset has been under continuous write by the 2026-11-12/13 night chains and today's
  print-day p80x60 searches; `hf_sync pack --groups text,dataset` + `upload` needs a GPU job
  boundary so the shards are not torn. Window missed at 01:26Z (2026-11-12_cont2 queue done) because
  a new print-day controller had already started; the next boundary is expected at/before the
  23:30 cut-off tonight (home80x60_day_2026-11-13).
- Next operator catching a boundary: check `tools\night_status.py` shows no live GPU search, then run
  `PY tools\hf_sync.py pack --groups text,dataset` and `PY tools\hf_sync.py upload` (PY =
  `.venv\Scripts\python.exe`; check `--help` first for exact flags; keep HF_HUB_DISABLE_XET=1).
- Final 2026-11-12 night report is committed: docs/evidence/NIGHT_2026-11-12.md (six night files +
  section-6 analysis); staged-vs-joint A/B verdict appended to STAGED_SEARCH_AB_2026-10-31.md.

## 2026-11-13 - Deferred from SOLVER_SPEED_IMPLEMENTATION_PLAN_2026-11-13 (to-do, not scheduled)
- Dense GMRES on CUDA/CPU with block-Jacobi (Huygens P3); bounded assembly/solve pipelining (Huygens P4).
- Persistent GPU context; direct-device pressure-to-field path; LU workspace pooling (profile first).
- Matrix-free/FMM spike (NumCalc first, Bempp OSRC, FMM3D kernels); adjoint/adaptive BEM; BEMAO/curved elements.
- Axisymmetric multimodal solver; half-space infinite-baffle formulation; reduced-order frequency sweeps.
- Huygens / hornlab-metal-bem same-mesh head-to-head on the collaborator Mac (chip/RAM not yet recorded).
- Geometric rear simplification (flat rear) as a physics ablation, only after C1/G4 density results.
- `curvature_npts` is a refiner, not a DOF saver: diagnostic use only.
- UI fidelity selector (Fast search / Detailed verification / Full-range check) and Simulation-details panel: after D2.
- Mesher role labels may not survive export physical tags; A4 may need an offline role-summary artifact from the mesher fork.
- A1b: after A1, route `compare/hornfab_side.py`, `compare/fake.py`, `tools/m3_measurement_pack.py` cache roots through `solve.cache.namespace()`.
- Optional legacy-cache adopt tool (hardlink legacy solve entries into a namespace) only if the owner confirms pins were unchanged over a date range.

## 2026-11-13 - C3 contract gap: `solve.freq_batch_size` (speed program E8)

Config key `solve.freq_batch_size` is a contract gap: a new `solve.*` key not enumerated in frozen `01_CONTRACTS.md`. Authorized under the owner's speed program (docs/queue/SPEED_ARCHITECTURE_PLAN_2026-11-13.md §14 Q3; implementation prompt E8), following the existing `cuda_fused` SolveSettings-field precedent. Added before the merge step; default None keeps every existing config and hash unchanged.

## 2026-11-14 - Bayesian integration release: timing check remains blocked

Real scalar pilot completed 18 screen + 6 verification calls with exact replay.
The broad release run failed the unmodified pre-mesh refusal timing guard at
264.0 ms; a targeted rerun failed at 104.4 ms against its unchanged 100 ms bar.
Its no-mesh-written assertion passed. Per the repeated-error rule, this line
stops here: owner CPU and GPU jobs are active and are not interrupted to obtain
a quiet measurement. No tolerance/test skip was changed. A quiet-host rerun or
separate measured performance investigation remains required before calling the
entire suite green. Sources: scratch/2026-11-14_bayes/release.log and
release_rerun.log; full report docs/evidence/BAYESIAN_STUDY_INTEGRATION_2026-11-14.md.

## 2026-11-15 - TOP PRIORITY: settle the brief/DI-slope objective and the lip/waist geometry before any new solves

What I was doing: continuing night E and preparing night F for the Crowe-style home horn (biradial,
ES spiral, R-OSSE rectangle, Crowe-X, Crowe sections).

What happened (owner, 17:15): pause the current Crowe-section run; do not run any new solves until the
brief/DI-slope scoring question is investigated and settled. The current parameterisation is not doing
anything interesting and the curves/parameters are not right. The night-E runner (11172) and controller
(36556) were stopped; e_crowe_home_s5678 stopped at ~62/96; gpu-clean run.

Evidence gathered before the pause:
- External research (three lanes; docs/research/typologies/HORN_WHITEPAPERS_2026-11-15.md): no primary or
  credible secondary source for "Harman prefers 1-3 dB/oct DI slope"; Olive 2004 has no DI-slope term;
  measured narrowing is ~2.6 dB/oct (Le Cleac'h FEA) and ~4.1 dB/oct (Crowe ES author data). A smooth
  2-3 dB/oct rise is acceptable only if monotonic, continuous at the XO, with a coverage floor and no
  in-band resonance. The v7 fixed DI target and the `diag` fixed-round reference are not supported for
  rectangular/creased mouths.
- K-law correction: denominator is the throat angle A = 0.9 B, not coverage B. At 700 Hz, 80 deg H needs
  496 mm (not 446) and 50 deg V needs 794 mm (not 714). The 480 mm V height holds 50 deg only to ~1157 Hz
  (at 700 Hz it supports ~83 deg). This is a physical limit, not a cell bug.
- Mouth termination: Geddes' verified rule is radius >= lambda/4 (35 mm -> ~2.46 kHz, 50 mm -> ~1.72 kHz,
  86 mm -> ~1 kHz). The 270-deg wrap superiority and the 180-deg cavity-resonance claim are unverified.
- Geometry gap: the current laws have no true under-surface lip return and no waist term. The Crowe-section
  construction also has a 153-176 deg outer-body/lip fold with inverted triangles (inner flare smooth;
  other cells have no edge >150 deg). The Crowe-section night-E scores are provisional.

What I tried: stopped the run/queue cleanly; rendered six 360-degree seed turntables; wrote the plain-language
decision brief and the white-paper memo; corrected the K-law and lip claims in the research notes.

What I need decided (before any new solves):
1. The objective/brief: DI-slope target (0 vs 5-6.6-8.6 dB/dec vs a 0-10 dB/dec deadband), `diag` weight/
   reference, and whether one brief ranks all families.
2. The geometry law: add a real under-surface lip return (and optionally a waist/panel outline) before more
   Crowe-X/ES/Crowe-section GPU; rebuild the Crowe-section side-wall/lip junction with consistent winding.
3. Whether to resume night E's remaining ext-throat/OSSE CMA/BO jobs under the base brief, or leave the GPU
   idle until 1-2 are settled.
No code/tolerance/test was changed for this block.


## 2026-11-15 - Owner-requested Crowe / ATH evidence preservation; no implementation

Read `docs/research/typologies/ROLLED_FAMILY_EVIDENCE_HANDOFF_2026-11-15.md` before further
family/typology, bound, master-generator, brief or optimizer work. It preserves the primary
research, axial/radial pucker correction, approximate Crowe section reconstruction limits,
prior integration/NaN mistakes, and qualifications to the current six-seed packet. It links
11 saved historical artifacts plus a file-hash manifest under
`docs/research/typologies/evidence_rolled_family_handoff_2026-11-15/`.

Real scalar pilot completed 18 screen + 6 verification calls with exact replay.
The broad release run failed the unmodified pre-mesh refusal timing guard at
264.0 ms; a targeted rerun failed at 104.4 ms against its unchanged 100 ms bar.
Its no-mesh-written assertion passed. Per the repeated-error rule, this line
stops here: owner CPU and GPU jobs are active and are not interrupted to obtain
a quiet measurement. No tolerance/test skip was changed. A quiet-host rerun or
separate measured performance investigation remains required before calling the
entire suite green. Sources: scratch/2026-11-14_bayes/release.log and
release_rerun.log; full report docs/evidence/BAYESIAN_STUDY_INTEGRATION_2026-11-14.md.

## 2026-11-15 - BO GUI WORK IS READY BUT NOT MERGED (MERGE AFTER THE NIGHTS)

- Worktree `C:\Users\hunte\Hrns\bogui-wt`, branch `feat/bo-gui`, based on `feat/bo-turbo-pareto`
  (`e25da03`) + `feat/sab-home-2026-11-14` (`29d202d`, then merged to `77635a2`). The tree is
  committed and pushed as `origin/feat/bo-gui` (`ef6a38a` + merge `56a3eb8`). Design:
  `docs/research/BO_GUI_DESIGN_2026-11-15.md`; evidence: `docs/evidence/bo_gui_2026-11-15/`.
- **Owner decision 2026-11-15:** keep it branch-only until the nights finish; no main PR/merge yet.
  The branch is 21 commits ahead of `origin/main` because it contains the in-flight
  `feat/sab-home-2026-11-14` integration (turbo, v7 flat band, landscape configs), not GUI-only
  changes.
- **Merge gate:** no merge while `bo_vs_cma_2026-11-15` or `sab_home_gpu_rest_2026-11-15` is
  queued/running, and no merge while any study is queued/running. The GUI is still inside
  `EXECUTION_CODE_FILES`, so any `hornlab_search/gui/**` edit invalidates a live study preflight.
  Confirm with `tools/night_status.py` + `runs/nights/queue_*.log` that no runner and no Julia host
  are live.
- **Order:** merge `feat/bo-turbo-pareto` first if the target lacks it, then `feat/bo-gui` (which
  already contains turbo + the 15 Nov docs). Resolve `docs/CONTINUITY.md`, `docs/ISSUES.md`,
  `docs/INDEX.md`, `docs/CODE_MAP.md` in the merge commit. Then run `compileall` and the offline
  GUI/study suite; check a **new** package preflight. Old packages keep their original pinned
  hashes and remain readable/runnable.
- **Already implemented:** slices 1-6 (BO view models + study-root index; convergence/calibration/
  sensitivity/design-space/trust-region/Pareto panels; turbo strategy card; compare-methods board;
  safe queue-write + child study) and the per-proposal prediction/trust-region/hyperparameter
  instrumentation. Final offline evidence: 57 focused tests pass, `compileall` and `node --check`
  clean, 12 screenshots at 1440/500 px in light/dark.
- **Deferred (handoff-optional slice 7):** partial-dependence curves and per-study dataset row
  identity. Excluding `gui/**` from the code pin is still an owner decision. The queue action writes
  a night file and never launches a second GPU runner; the owner launches it.

Important new source check: Keele's A is included throat angle, B full beamwidth; A=.9B and
slope tan(A/2). The packet's accompanying plain brief contains conflicting half-angle wording.
The sizing relation is empirical; do not promote it into a universal hard limit. Also audit
"shape-only" labels, blanket EPW-error/source-cutoff assertions, and return/body vocabulary.

Readiness remains **not established**. Saved geometry/worker/GP evidence is not acoustic design
acceptance. Preserve the owner's 17:15 no-new-solves hold and the old three designs. This pass
changed only evidence/docs; no code, bounds, briefs, queues, processes or solves were changed.

## 2026-11-15 — Rolled/ATH/Crowe audit completion and remaining admission gates

Read `docs/research/typologies/audit_2026-11-15/HANDOFF.md`. Critical new source finding: FaitalPRO HF1440 specifies35.8mm combined exit, not a2deg cone; preserve18mm/2deg as historical model assumptions.32 stored scores replay exactly. Crowe raw fold angles reproduce but original indexed winding is consistent. Source/body/physical control and objective decisions remain senior work. Priority spiral execution, actual CPU mesh/resume and two real spatial-resolution seed diagnostics now have evidence;26 frozen configs load. Guarded queue is held, no BO and no launch. Budget30 valid targets does not hard-cap retries/verification; finish accounting before release. No original source/brief/domain changes or commits in this audit.

## 2026-11-15 — Senior admission pass: spiral cell approved, release stays owner-held

Follow-up to the audit block above; read
`docs/research/typologies/audit_2026-11-15/ADMISSION_DECISIONS.md` first. Decisions recorded:
source = idealized-source target (18mm/2deg historical interface preserved); objective = brief
7d7d2d0cf048 frozen (no slope swap); convergence left open and carried explicitly by pilot
validation. New evidence: `SPIRAL_CAPABILITY.json` (3 isolated box-extreme solves: dJ −0.111 /
−1.071 / +3.475 = 76x/734x/2380x the −0.00146 two-mesh noise) and `spiral_body_witness.json`
(zero transversal nonadjacent triangle intersections on seed EPW6 + 3 extreme meshes; min
sampled nonadjacent clearance ≈0.000733–0.000745 m in wrap/lip regions; true fixed-z quarter
sections computed; witness predicate has crossing/fold/parallel fixtures).

Queue accounting reconciled at code level (strict mode): 45 draws INCLUDE the seed, cache hits
consume draws not budget, retries consume backend_calls not draws, refusals consume draws; ALL
strict stops exit 0 so morning review must read run.json stop_reason/budget_counts/strict.
Winner verification route = `tools/geometry/verify_rolled_rect_night.py` (rolled_rect_cli has NO
verify-night; its pinned bytes must not be patched); verify identity ≈3–4× a screen solve, 2
extra solves for the night, outside the 30/45 accounting. Night planned total = 64 fresh acoustic
solves (2×30 discovery + 2×1 verification). admission.json: spiral cell status=approved with gate
ledger + accounting; `full_search_released` stays false — verified fail-closed (launch attempt
exits 1 with HELD). Do NOT link scratch diagnostic caches into the default cache (namespace
p2-b4bfdad98ff1 would hand the seed a free budget row). No commits, no original recipe edits, no
Bayesian jobs; GPU hosts cleared after each of the 3 diagnostics (VRAM back to desktop baseline).

## 2026-11-16 - Section pucker / square X 25x2 pilot; parameter learnings (owner correction)

- Owner correction accepted: the first `rf__section_axial_strong_v7` carried the visual-study box
  (fixed 417x203 mouth, depth 194-202, `h_depth_scale` 0.99-1.01, crown 18-22, junction fixed 32).
  Those are not acoustic optimization levers. The latest `hl__crowe_panel_home_v7` best sat at
  width 579.7, height 292.9, depth 262.1, `h_depth_scale` 1.098, crown 39.7, junction 24.4 (J 16.92),
  so the old box could not reach the useful region.
- The pucker is a parameter of the section family, not a typology. `sp__strong_v7` is geometrically
  identical to the canonical section family at axial 7/9 (max point diff 9.6e-7). The legacy `sp__*`
  GUI entries are removed; `rf__section_axial_strong_v7` is the visual reference and
  `rf__section_axial_home_v7` is the optimization cell.
- 25x2 pilot, seeds 1234/5678, same home brief:
  - `rf__section_axial_home_v7`: best 17.3982 / 17.3970 (seed 17.9511). Best width 593-599, junction
    16.0-16.1 (lower bound), crown 33-36, axial H 6.8-8.4, axial V **0.37-3.35** (collapses).
    The vertical pucker is not a useful search dimension; width, junction and crown are.
  - `hl__crowe_x_square_v7`: best 8.8171 / 8.2046 (seed 9.2356). `sf_amt` **0.42-0.47**, a_h/a_v
    33-34, L 222-225, s 0.28-0.32, n 2.06-2.11, lip 22-27, wrap 113-121. It is 9.2 J better than
    the section pucker and is the closer reference look. It had 12/8 `invalid_envelope` refusals.
- Next steps:
  1. Cut `rf__section_axial_home_v8`: fix `g_axial_v_mm` at 0, keep `g_axial_h_mm` 0-12 optional,
     widen junction lower bound to 12, keep width at the 600 envelope or change the envelope first.
  2. Cut a square-X v8 with the same envelope coupling and `sf_amt` seed 0.45; 60-96 evaluations.
  3. Decide whether the square X (better J, square look) replaces the 80x50 landscape target or
     remains a look-first probe. Do not rank 25-eval pilots as converged.
  4. GUI restart/hard-refresh after pulling; parameter catalog and section-pucker bridge changed.
- Evidence: `docs/research/typologies/SPIRAL_PUCKER_VS_RADIAL_RIDGE_2026-11-15.md`,
  `docs/renders/2026-11-15-25x2/README.md` + `best_designs.png`,
  `docs/renders/2026-11-15-pucker/strong_a_vs_canonical.png`.
- No running GPU job was interrupted. `bo_cov_pilot_2026-11-16` finished at 01:47:41Z before the queue
  started; the four runs completed and the GPU was cleaned after each.

## 2026-11-17 (agent) - sigma0/bound-width coupling measured; guidance institutionalized, no code changed

- Ask (owner): "make sure agents see this" — don't hardcode sigma0, put it where agents read.
- What was measured: same 12-key config (`hl__...` klangfilm b3_soft, brief smooth) ran twice.
  sigma0 0.25 + global generator bounds: 24/45 valid rows at the flat 1000 penalty, never improved
  the seed, 45 GPU evals wasted (`20261117T070714Z-screen-2dabac`). sigma0 0.10 + seed-centered
  ±30 % bounds: best J 6.401 → 2.819 (−56 %), 9 refusals (`20261117T071329Z-screen-e4f90d`).
  Official backing: pycma docstring (sigma0 in optimizer units, no default), Hansen tutorial
  1604.00772 σ semantics + §B.5 repair warning, Practical Hints x0 ± 2σ0 coverage and local-improve
  σ0 ∈ [0.001,0.1]. Evidence with pasted run rows and the ~80-run retrospective table:
  `docs/evidence/SIGMA0_ANALYSIS_2026-11-17.md`.
- Where it now lives so agents see it: `hornlab-search-economy` SKILL.md check 3 (measured backing
  paragraph + stage-based starting points + storm signature), one routing line in `AGENTS.md`
  ("sigma0 rule (2026-11-17)"), ISSUES.md dated entry. `search/cma.py` deliberately untouched.
- Filing gap to note: `docs/plan/12_RESEARCH_BASIS.md` is frozen (plan/**), so the research-basis
  citation for the CMA-ES sources lives in the evidence doc, not in plan. If senior prefers the
  citation mirrored into an owned doc, say where.
- Possible policy follow-up (owner decision): make the preflight's sigma expectation a `--strict`
  gate for night queues (warn today, fail under --strict/HORNLAB_GPU_LOCK=refuse nights).
- No GPU job was interrupted when this entry was written (live b3 run `e4f90d` proceeded through
  the commit; git mutations only).

## 2026-11-17 - WP 0.9: wire `recipe_metadata` into `evaluate._persist` (file not mine)

`hornlab_search/design/recipe_meta.py::recipe_metadata(design, mounting=mounting_of(cfg))` exists and is
already written into `design.json["generator"]["recipe_meta"]` for generator designs (via
`GeneratedSpace.provenance`). Plain-family designs have no generator block. Requested change in
`search/evaluate.py` `_persist` (after `dj` is built): `dj["recipe_meta"] = recipe_metadata(ev.design, mounting=st.get("mounting"))`
when `st.get("generator")` is falsy. Additive key only; `design_hash` is unaffected.

## 2026-11-17 (local orchestrator) — QUESTION: which run is "the lane's latest run"?

`space_card.py`/`links.py`/`search_preflight.py` all pick a lane's evidence run by the config
`name:` alone. On this checkout a lane name is reused across briefs and study kinds, so the newest
same-name run is not necessarily the run the lane's current config would produce. Two symptoms:

1. `links.py` (used for the new `data_agrees`) may read a run under a different brief. All 20
   run-backed links came back `false`, so no approval rests on a "true" verdict, but the scope of
   the claim is "the newest run with this `name:`", not "this lane under this brief".
2. `search_preflight.py --from-runs <that run>` returns `history_unusable` on almost every home
   lane, e.g. verbatim:
   `warm-start history is unusable: runs\20261115T150043Z-screen-d1ebf6: warm_start refuses
   objective version/brief mismatch (run v7, this config v7; set search.warm_start.allow_cross_brief:
   true to override)`.
   The message prints both versions as v7, so the refusal is the brief comparison (or the proposal's
   rewritten `brief_file` string). Consequence: the economy gate's "expected in-basin hits" cannot
   be computed for any proposal, which is the number C6/B6 planning needs.

Questions for the senior pass: (a) should the tools select runs by `(name, brief hash)` with a
fallback and a printed warning; (b) is the brief comparison hashing the path as well as the bytes —
if so, `space_propose`'s rewrite of `brief_file` to a repo-relative path is what breaks it; (c) if
neither, the run's `run.json` brief must be compared directly and the tool message corrected.
No code changed for this; recorded rather than improvised (rule 10).


### 2026-11-18 - feat/woofer-system-v0 single-worktree exception (horn + vented-woofer system project)
The 2026-11-18 master handoff (HornFab + Boundary Lab modular horn-woofer systems, owner-issued) explicitly
authorizes ONE task worktree for this project: C:/Users/hunte/Hrns/hornlab-woofer-system-wt, branch
feat/woofer-system-v0, base 1e9f71b (71 commits past the handoff's verified remote 1d6ebc8). This records the
owner-requested exception to the 2026-11-12 consolidated-checkout amendment: for THIS project, work happens in
that single worktree; the canonical checkout is not written by its lanes (parent integrator keeps git control;
GPU lane status was checked live and is busy - job c_rrect_100w_rc3 on night cd_rrect_2026-11-17 - so the
project stays CPU-only until a Stage 4 senior gate). No per-worker worktrees are created; the four Stage 1
lanes share one worktree with disjoint file ownership. Stage 0 committed at 928488f (additive
hornlab_search/system contracts+provenance; SYS-01 bassbox z_in=e/i red-to-green fix in tools/bassbox.py +
tests/test_bassbox.py). Saved-horn inventory fact (lane A audit, canonical runs/, read-only): 3047 assets in
the newest 60 run dirs; 3003 carry complex p_h/p_v/p_balloon as stored but in exp(-i omega t) unit-normal-
acceleration drive, so 0 assets qualify as EXACT_COMPLEX under the system contracts as stored; the sanctioned
conversion path is compare/hornfab_side.accel_to_canonical at an import boundary with SCREEN_COMPLEX_APPROX
labeling only - no phase imputation. Project evidence docs: docs/research/system_woofer_2026-11-18/ (in the
worktree).


### 2026-11-18 - Fable integration findings (local orchestrator; STEPS 2b/2c of LOCAL_AGENT_PROMPT_2026-11-18.md)

1. **rho20 per-band authority contradicts the §10.2 "inferred" row.** `u3_authority.py`
   per-band run (`docs/evidence/throat_hv_2026-11-18/authority_A_vs_v8.json`, CSVs beside it):
   rho15 (A_r15 vs v8) authority **false**, max band move 1.84° H — consistent with §10.2. But
   rho20 (A_r20 vs v8) authority **true**: 3.12° H in 2500-5500 Hz, V 0.56° (< half), i.e. the
   whole-band means (H +0.95°) masked a just-over-threshold single-band move. §10.2's
   "A: v8 → A_r20 = no [inferred]" and the broader "rho inert in this envelope" reading are
   contradicted at the threshold. G5/R9 was NOT re-decided; the two §10.2 rows are left pending
   senior review instead of being written as "verified no authority". Phase 3 winner vs B_o50
   (`authority_B_p3_vs_o50.json`): authority **false** — that "not judged" row is now just a
   verified no-authority/tie row (ΔJ 0.0896 < 0.13). Decide whether marginal single-band rho20
   authority changes the park, or the 3° U3 threshold needs a "borderline" band.
2. **Night job logs are UTF-8, not UTF-16.** `tools/run_campaign_night.py` opens job logs with
   `encoding="utf-8"`; the handback §9 / review §8 recipe (`-Encoding Unicode`) yields mojibake
   and zero matches. Working decode: `Get-Content -Encoding UTF8`. All 9 §8 ids decoded with it;
   causes appended to the review (fix candidates listed there — no code changed yet).

3. **v7 frequency floor discrepancy (needs a protocol reconciliation before any tie call).** The
   rescore tool's new `floor` subcommand (top-28 screen↔verify same-mesh pairs over the home-brief
   runs, 257 pairs) measures the v7 frequency floor at **0.310 J**
   (`docs/evidence/v10_rescore_2026-11-18/results/floor_v7_summary.json`), while the PUBLISHED v7
   floor (D8) is **0.13 J** — a factor ~2.4. Same command shape gives v10 0.468 J and v10_slope5
   0.486 J (257 pairs each). Until reconciled, ties keep using the published 0.13 (README
   acceptance #3 wording preserved), but every "A beats B by < floor" call on the critical path
   should cite WHICH floor it used. Possible causes: different top-N, different pairing, stored-vs-
   replayed metric differences; not resolved here (owner directive: no scope creep).

## 2026-11-18 — lane C: BL headless result reader + `import_results` hook (append-only)

Lane C (worktree `hornlab-woofer-system-wt`, branch `feat/woofer-system-v0`) added two NEW owned
files: `hornlab_search/system/boundarylab/bl_results.py` and `tests/system/test_bl_results.py`
(+ fixture `tests/system/fixtures/bl_results/reference_run/`). No existing file was edited.

HOOK NEEDED in `hornlab_search/system/boundarylab/import_results.py` (recorded here, not applied —
that file is outside this lane's ownership). `detect_result_artifact()` (lines 32-53) classifies only
`.blabsp` ZIPs and `.blab.json` projects. Add a directory branch before the suffix checks:

    if p.is_dir():
        from hornlab_search.system.boundarylab.bl_results import is_bl_headless_result_dir
        if is_bl_headless_result_dir(p):
            return ResultArtifact(kind="bl_headless_result", path=str(p), manifest=None,
                                  notes=("BL headless result directory; read per-excitation "
                                         "complex bases with bl_results.read_bl_headless_result",))

and either extend `read_blabsp_manifest()` or add a sibling `read_headless_result()` that delegates
to `bl_results.read_bl_headless_result(p)`. Do not duplicate payload parsing: `BL_HEADLESS_SCHEMA`,
`is_bl_headless_result_dir` and the typed reader already live in `bl_results.py`. The `kind` string
is the only naming decision left.

No BL solve was run. Schema pinned to installed BL 0.5.0 HEAD
`15f9a89245a9adfec8c2f0006c164953ce381e58` (file SHA-256s in `bl_results.BL_SOURCE_PINS`). The one
unverifiable-without-a-real-run field is recorded as `BLOCKED_BY_BL_RESULT_FORMAT`: the literal
`axes` labels BEAT writes for `exterior_pressure` are not defined in BL's Python source (they are
copied verbatim from the engine result at `src/blab/headless.py:469`); the reader prefers the JSON
labels and falls back to the documented `(excitation, observation)` shape order.

## 2026-11-19 resolution: lane C's `import_results` hook APPLIED (append-only)

The hook recorded below (2026-11-18, lane C) has been applied by the parent integrator in
commit `c18410c`: `detect_result_artifact` now classifies a BL headless result *directory*
as `kind="bl_headless_result"` before the file-suffix checks (unknown-but-existing
directories classify as `unknown`, never crash), and `read_headless_result()` delegates to
`bl_results.read_bl_headless_result` with no duplicated payload parsing. Pinned by
`tests/system/test_import_results_hook.py` (4 tests). The `BLOCKED_BY_BL_RESULT_FORMAT`
disclosure remains open (it needs a real solved run to close); the hook itself is DONE.

## 2026-11-19 Fable senior: score-term audit of the v10 home brief (append-only; integrator action requested)

CPU-only replay of stored responses (exact parity to the published v10 fleet column). Full write-up and
reproducible script: `scratch/fable_architecture/score_term_audit_2026-11-19/` (REPORT.md,
score_term_audit.py; outputs in `runs/analysis/score_term_audit_2026-11-19/`). Nothing committed, no queue
touched, no default changed.

- Every top v7/v10 family (fold_warm, morph, ext_throat) passes `load` through a ~half-octave Re(Z) hump of
  ~1.8x at 650-900 Hz (on the 700 Hz XO) with a +8-9 dB on-axis / +10-11 dB power bump; corridor-compliant
  rosse_rect_cd / tritonia (RMS miss 0.08-0.3 deg) lose 1.2-2.5 J on `load` alone.
- `load` is 56% of screen->verify variance; directivity sub-J floor is 0.055 J on the top-28 (vs 0.468).
- `dislope` (58% of J) is the de facto corridor enforcer; weight 0 promotes beaming horns. Rejected:
  dislope=0, a side-lobe term, preferred_edge->max_edge.
- Requests for the integrator: (1) hold B6 matched reruns of fold_warm/morph/ext_throat on the current grid;
  (2) queue when the GPU lane frees: one dense 400-1400 Hz (1/12 oct) re-solve of six stored geometries
  listed in REPORT.md decision 4, HORNLAB_GPU_LOCK=refuse; (3) `tools/analysis/rescore_identity.py` rows
  store the leaf run name ("screen") for nested study-* runs - 35/271 audited rows unlocatable from the row;
  store the path relative to runs/.
- Owner question (blocks any new score identity): does "loading to 700 Hz" admit a resonant Re(Z) hump, or
  must loading be smooth/broadband with no in-band resonance (the 2026-11-15 research criterion)?

## 2026-11-19 Fable senior: Gate A correction to the score-term audit (XO "hump")

The full write-up is `scratch/fable_architecture/xo_loading_gateA_2026-11-19/REPORT.md`. It was a CPU, read-only replay; outputs are in `runs/analysis/xo_loading_gateA_2026-11-19/`.

**Correction.** The audit's F6 "+8-9 dB on-axis / +10-11 dB power at 650-900 Hz" were unit-ACCELERATION levels. The solver drives unit normal acceleration (`meta.spl_reference`).
- At unit velocity, fold_warm is -1.6/+1.5 dB on-axis and +1.3/+2.8 dB power at 643/828 Hz relative to 2 kHz.
- The power figure equals 10 log10(Re z ratio), 2.7 dB.
- Balloon power over throat input power is 0.96-1.00 for all six designs on both grids, so the stored data are consistent.
- The feature is one Re z overshoot near cutoff (max 1.8-1.9, reactance crossing zero, |Gamma| 0.58 -> 0.13). It is not a standing-wave train.
- rosse and tritonia are 5-8 dB UNDER-loaded at 643-828 Hz. With an HF1440-class driver bracket and an ideal 700 Hz HP they sit 6-9 dB below fold_warm at 643 Hz. `load` charges them for a real deficit.
- The real ripple is ext_throat a23763f1c6fc: Re z 0.59 at 1.2-1.4 kHz and a 3.1 dB power residual. That is a finalist check item.

Withdrawn from the audit: F6's inference, decision 4 (the six-design dense solve as framed), decision 5 (the owner question on resonant loading) and decision 3 (the hold on J-only continuations). F1-F5, F7, F8 and decision 2 (no B6 reruns on the current grid) stand.

**Requests to the integrator (please commit; Fable does not run git):**
1. Commit `scratch/fable_architecture/xo_loading_gateA_2026-11-19/`, the correction banner in `scratch/fable_architecture/score_term_audit_2026-11-19/REPORT.md`, and the audit script folder. They are not on public main yet.
2. Commit the additive provenance fix in `tools/analysis/rescore_identity.py`: rows gain `run_path` relative to runs/, and `run` is unchanged. It comes with a test in `tests/test_tools_analysis_rescore_identity.py`; 13 tests pass. Historical rescore files are not rewritten.
3. Replace the earlier dense-solve request with an optional, owner-gated job: 3 designs (fold_warm 00826f071b24, ext_throat a23763f1c6fc, rosse fd45d3b5e62f) at 1/24 octave over 450-1800 Hz with `HORNLAB_GPU_LOCK=refuse`. Its purposes are the overshoot Q, the ext_throat dip and dense input for a ringing check. Nothing in the scorer waits on it.
4. Duplicate hashes: 205 hashes have more than one design dir. Of those, 95 are screen+verify pairs, 99 are bit-identical, 2 differ by under 1e-6, and 9 are on different meshes (epw12 refine), differing by up to 0.21 dB. The same hash does not mean the same field. Resolve rows by their own run (`run_path`).

**Owner decisions still open:**
1. The V corridor onset (audit F5).
2. GPU time for item 3.
3. Real HF1440 T/S data, from an impedance-jig fit or from FaitalPRO. Bl, Mmd, Sd and fs are unpublished.

### 2026-11-19 addendum: the driver is open (owner)

- The owner says HF1440 is not the only option. The Gate A horn conclusions are driver-independent across all 32 bracket drivers:
  - fold_warm over rosse: +4.3 to +7.4 dB on-axis at 828 Hz re 2 kHz, and +5.4 to +9.2 dB at 643 Hz with a 700 Hz HP;
  - fold_warm over tritonia: at least +2.6 dB;
  - fold_warm smoother than rosse by 1.3-2.2 dB.
- The bracket's Bl of 12-18 covers the published 1.4" values: 18 Sound ND1460A 13.5 and RCF ND950 17.6.
- No 1.4" pro driver checked publishes Mmd, Sd or fs. That covers HF1440, ND1460A, NSD1424BTN, NSD1460N, ND950, CDX14-3040 and CD-1114Fe.
- Published minimum crossovers (all 1.4" exit):

  | Rating | Drivers |
  |---|---|
  | 0.7 kHz | HF1440, CD-1114Fe |
  | 0.8 kHz | ND1460A |
  | 1.0 kHz | CDX14-3040 |
  | 1.2 kHz | NSD1424BTN |

- The real-driver owner decision is retired. Driver choice now matters only for absolute level and headroom, and that needs an impedance fit whichever driver is chosen.

### 2026-11-19 closing: owner directed commit + push of the Fable senior work

- **Commit and push.** The owner directed the commit and push in chat: "get all this buttoned up ... commit push". The commit is on `hornfab-all-2026-11-18`.
- **Committed items 1-2 of the Gate A integrator requests:**
  - the reports and scripts, force-added under `scratch/fable_architecture/` (the score-term audit with its F6 correction banner, and Gate A);
  - `docs/evidence/xo_loading_gateA_2026-11-19/`;
  - the `run_path` provenance fix and its test.
- **New:** `tools/analysis/xo_loading_report.py`, the report-only finalist diagnostic recommended by Gate A.
  - Use it on V2 or PR #75 candidates against their exact host controls, before any acoustic-superiority claim.
- **Still open:**
  - item 3, the optional dense re-solve (owner-gated GPU);
  - the V corridor onset decision.
- **Not touched:** the unrelated uncommitted GUI edits in the working tree (`hornlab_search/gui/*`, `tools/gui`, `tools/system`, untracked hw-stage files). They are not in this commit.

## 2026-11-19 (late) - Fable senior: compact400 (400 mm cube) identity + next-10 night STAGED

- **Measured (CPU).** 16,270 stored designs fit a 400 mm cube. The 1 kHz corridor is reached mostly by
  2-inch ATH core-law horns: only 2 HF1440 designs qualify. A 1.4-inch horn in this box is the archive's
  least-explored cell. The compact register's slate (460-590 mm) never targeted it.
- **Decided (within delegation, no default changed).**
  - New opt-in brief identity `compact400_xo1000_1400_hf1440_v10xo`: v10 scalar unchanged, envelope
    400/400/385, F_X 1 kHz.
  - Floor 0.1293 J. It is fleet-sourced, so re-measure it on compact400 pairs after the night.
  - Stored bar 1.7302 (TwinRay `bbe858b5b6a4`).
- **Staged, not launched:** `docs/queue/compact400_next10_2026-11-19.yaml`. 8 cube lanes plus the two
  home v10 s2w warm starts that Q3 asked for. All shape_check PASS and preflighted.
- **Integrator:** launch needs owner GPU approval (~3-5 h). The jobs are independent of the GUI lane's
  uncommitted work, which was left out of this commit, as was the other lane's
  `BUDGET_DRIVER_SHORTLIST_AUDIT_2026-11-19.md` and its INDEX line.
- **Applicability gap (recorded in the brief).** The population that motivates the 1 kHz onset is 2-inch.
  Whether the HF1440 throat holds it in this box is what the lanes measure. Ideal-source screens only.

## 2026-11-22 - Local orchestrator: brief size envelope is switchable off (owner decision)

- **Decision (owner, 2026-11-22).** The brief size envelope must not refuse a search candidate.
  `envelope.enforce: false` replaces the brief's build box with one absolute `envelope.sanity_max_mm`
  ceiling per dimension (default 1200 mm; nothing grows toward the 1524 mm example). Size becomes a
  post-hoc filter on finalists, not a search refusal. `enforce` absent/true keeps the historical
  limits and messages byte for byte, so every existing run, brief hash and floor stays valid.
- **Implementation.** `config.effective_envelope_limits(brief) -> (w, h, depth, enforced)` is the one
  source; used by `search/evaluate.envelope_violation` (post-mesh), both pre-mesh estimators in
  `design/generators/registry.py`, and `tools/shape_check.py`. Refusal text says "sanity envelope"
  when enforcement is off. New brief keys validated (`enforce` bool, `sanity_max_mm` finite > 0).
  Tests: `tests/test_design_envelope_estimate.py` + `tests/test_config.py`
  (`84 passed` with `test_config_grid.py`, 2026-11-22).
- **Identity.** `*_open` briefs are NEW score identities (brief name + content changed); their J must
  never be ranked against closed-envelope runs or the published floors.
- **Measured background.** Every refusal in the 2026-11-22 queues was `invalid_envelope` from the
  pre-mesh estimate with zero tolerance; `g_L_mm` was the driver (c500: 6 % refused below 260 mm,
  50 % at 260-280, 100 % at >=280). Post-change 32-sample preflight on the opened boxes: no envelope
  refusals at all; the remainder are `invalid_geometry` at the newly opened extremes (37.5 % home
  Fold, 0-28 % elsewhere).
- **Not changed.** No objective/scalar change, no default flip, no frozen contract edit, no run dir.

## 2026-11-24  task-05  runtime cuda_oom: beat_cuda CUDA out of memory
What happened: RuntimeError('Out of GPU memory') on C:\Users\hunte\Hrns\hornlab-search\runs\20261124T052425Z-screen-da8e70\designs\cceac2918759\mesh.msh (n_triangles=10515, n_dof=None, quadrants=1)
What it means: the dof cap in TOOLCHAIN.md / the YAML is wrong for this GPU state (or a stale Julia host held VRAM; run solve.worker.clear_stale_hosts and re-test from a clean state before changing the cap, AGENTS.md hygiene rule 7).
(Appended automatically by hornlab_search.solve.base.note_failure_for_senior.)

## 2026-11-24  directivity attribution: queue argv[0] must use backslashes when the runner is started outside queue.ps1
What happened: `tools/run_campaign_night.py --night docs/queue/directivity_attribution_2026-11-24.yaml`, started from a
Git Bash shell in the canonical checkout, failed all 8 `kind: command` jobs at launch with `[WinError 2]` (no solve
ran; GPU untouched; logs kept in `runs/nights/directivity_attribution_2026-11-24_launchfail/`). The night file used
`argv[0]: .venv/Scripts/hornlab-search.exe` like the earlier 2026-11-24 queues. Reproduced from PowerShell too:
`subprocess.run(['.venv/Scripts/hornlab-search.exe','--help'], cwd=repo)` -> FileNotFoundError, while
`'.venv\Scripts\hornlab-search.exe'` -> rc 0. Relaunched with backslashes; 8/8 then ran.
Suggested fix (runner owner): resolve `argv[0]` against `repo_root` with `Path(...).resolve()` before `Popen`, or
document backslash/absolute paths for command jobs. Not changed here (not my file).


## 2026-11-25  CD-backbone pass: two pre-existing failures in tests/test_design_generated.py are not from the backbone kernel
`tests/test_design_generated.py::test_failure_marker_replays_without_counting` and `..._is_ignored_after_a_library_change`
fail in the working copy: the refusal path now returns `invalid_envelope: generator: GeneratorError: invalid_envelope: mouth
800 x 800 mm ...` while both tests assert `ev.error.startswith("invalid_geometry")`. The prefix comes from the uncommitted
`invalid_envelope:` raise in `hornlab_search/design/generators/registry.py` (another lane, 58 changed lines), not from
`_cd_backbone_v1.py` / `cd_backbone_family.py` (their own 32 tests pass; `tests/test_design_generators_grid_rows.py`,
`tests/test_mesh_build_grid_rows.py`, `tests/test_design_generated_recipe.py` and both dispatch tests also pass).
Suggested fix (registry lane): either keep `invalid_geometry` as the outer prefix for generator-refused envelope
violations, or update the two assertions in the same commit as the prefix change. Not touched here (not my files).


## 2026-11-25  Sculpted-throat lane: new kind throat_sculpt_v1 is NOT registered in the dispatch tuples (digest hazard)
`hornlab_search/design/generators/throat_sculpt_family.py` (+ kernel `_throat_sculpt_v1.py`) is complete and tested
(`tests/test_throat_sculpt_geometry.py`), but adding it to the `for family in (...)` tuples in `grid.py` (4 blocks),
`mesh/build.py` and `design/generated.py` would change `grid.py`, which is in `rows_bb_v1`'s `_sources()`: the digest
`3ce85c423949...` currently matches ~300 designs saved today by `cd_bo_cohort_2026-11-25`, and that night's queued
`explore_verify_tops` re-verifies them. So the registration was left out on purpose.
Exact change needed (byte-wise, keep CRLF in grid.py/generated.py): replace `rim_beak_family, ` with
`rim_beak_family, throat_sculpt_family, ` in those three files (14 occurrences); diff staged at
`docs/research/typologies/sculpted_throat_2026-11-25/dispatch_registration.patch`. Apply it after the night no longer
needs the current rows_bb_v1 digest, and record the digest bump in that commit. Until then the lane runs through
`tools/geometry/throat_sculpt_pilot.py` (resolve -> build_grid_mesh -> solve -> v11 score), which needs no dispatch.

## 2026-11-27 - research view: cd_backbone analyze.py cross-fidelity check (read-only finding)

`docs/evidence/cd_backbone_2026-11-25/analyze.py` main() computes `checks` for the `*_epw9` rows against the
epw-6 control (`check(k, v, a)` with `a = runs['control']`). PREDECLARED's refined-mesh gate needs the six rules
at epw 9, so V-not-narrower, loading and J should use `control_epw9`. Re-evaluated in
`hornlab_search/research/sources.py::_refined_mesh_verdict`: both epw-9 rows still pass. Not edited (evidence
owner's file); suggested change: pass `runs['control_epw9']` as the control for `*_epw9` keys.


## 2026-11-28 - collaborator portability and README cleanup (local, pending integrator)

Six isolated files edited, no staging/commit/push and no changes to geometry, objective,
queue, datasets or solver workers: README.md, hornlab_search/system/horn_assets.py,
hornlab_search/system/horn_full_domain.py, tools/system/audit_saved_horns.py,
tests/system/test_horn_assets.py, tests/system/test_horn_full_domain.py.
System saved-horn discovery now defaults to the editable source checkout's runs/ and
honours HORNLAB_SYSTEM_RUNS_ROOT in both readers; explicit runs_root still wins.
README separates historical status and live guidance, adds first-time venv creation,
repairs links and distinguishes code from data. No fresh install or full BEM test claimed.

Targeted local validation (single thread caps, no pytest cache):
    .venv\Scripts\python.exe -m pytest tests/system/test_horn_assets.py tests/system/test_horn_full_domain.py tests/system/test_horn_import.py -k 'not full_domain_rebuild_closes_the_reference_case' -p no:cacheprovider -q
    ................................                                         [100%]
    exit 0
The live CPU mesh rebuild was deliberately not run alongside ongoing work. Scoped git
diff --check passed; README relative Markdown links resolved.

Integrator: stage these exact paths plus this note when ready; coordinate required
CONTINUITY/ISSUES updates in the eventual integration commit. Do not blindly stage all.
Score registry (currently another lane's dirty file) has duplicate 'source' under
home_landscape_v7_smooth; ACTIVE_STATE/START_HERE still mention v7 as default.
Reconcile with the remediation lane before release rather than editing its work here.


## 2026-11-28 - release-only follow-up (main handoff; no size cleanup)

Updated docs/guides/BETA_QUICKSTART.md with clean-clone and fast-forward-only
update commands, no-data GUI startup, optional extras and no active-worker cleanup.
Local pip check: No broken requirements found. CLI --help and gui --help printed
successfully. Offline GUI/discovery/pin URL tests: 59 passed, exit 0.

Release blocker found in PR #78: commit 24e5732b strips UTF-8 BOM from
hornlab_search/design/generators/_rolled_rect_terminal_v1.py. That file is included
verbatim (except newline normalization) in rolled_terminal_family.implementation_digest().
Measured by applying the adapter hash algorithm to Git blobs:
  origin/main and local: c66d2254d1c5e0b7188f3cde0d7939138be1b948c9580844e2394460620ab75a
  PR #78 head:          0efa94708bd1fc588755382eda056b0a073f2b0660fd578c950b00ce2518c163
_check_recipe requires the exact digest. Do not merge this formatting edit blindly:
restore the original kernel bytes in PR #78 and exempt only the legacy frozen file from
BOM enforcement (or implement and test an explicit compatibility contract). The four
rolled_terminal_2026-11-20 configs use this family; extent of saved-run impact not counted.
Check existing rows_bb_v1 replay refusal separately. Do not edit grid.py as housekeeping.

Main at 6de84033 still has failed CI; PR #78 at af910ad5 has green Linux CI and docs
but is draft and not tested in combination with integration branch ce140a67 or dirty work.
Parent integrator should resolve digest issue, check the Windows-only test gates and CI
coverage, then integrate #78 and approved completed lanes. Defer unfinished experiments,
conflicting PR #75/#77 and repository-size/branch cleanup. Validate final combined SHA in
CI and a clean checkout with no private data; explicitly verify GUI start and report
whether optional solver/data capabilities were tested. Only then hand off main.


## 2026-11-28 - clean-data GUI smoke and branch integration rehearsal

Added tests/test_gui_empty_checkout.py (untracked, include in release commit).
Real loopback HTTP server with a synthetic empty-data checkout and two shipped YAML
files, GPU probes stubbed: index.html, app.js, runs/campaigns/leaders (empty),
briefs/configs, status, studies, system cases/readiness, research snapshots all passed.
Command: .venv\Scripts\python.exe -m pytest tests/test_gui_empty_checkout.py -p no:cacheprovider -q
Result: . [100%], exit 0. No fresh package install or browser JS execution implied.

All four Git dependency repositories are public and the exact pyproject.toml SHA
resolved via GitHub API (mesher 55da4f46, BEAT 38e5b1f8, plots 9e4a6d0d,
crosscheck 8e691060). No inaccessible fork found; a clean install is still required.

Read-only three-way merge rehearsal of committed ce140a67 with af910ad5:
docs/CONTINUITY.md and docs/ISSUES.md have conflict markers; docs/CODE_MAP.md
and docs/evidence/CATALOG.md changed in both but no conflict markers reported.
No production-code textual conflict reported by git merge-tree (legacy mode);
this does not test semantic compatibility or include uncommitted agent work.
Preserve both sets of log entries. PR #78 fingerprint blocker remains.

Release integrator should include this new smoke test with the prior eight modified
paths, test the exact final candidate SHA on a clean machine/CI, and publish main.
No branches deleted, staged, committed, merged or pushed by this lane.

## 2026-11-29 ~01:35 (HF push lane) � network flapping kills hf upload

Two consecutive 	ools/hf_sync.py push --lab hunter-4060 --out ..\.hf_stage_hunter_20261128_text
--groups text,dataset attempts aborted mid-dataset-000.tar with getaddrinfo failures /
WinError 10054/10060/10038 against the LFS endpoint. Probes: endpoint unreachable 0/6 at ~01:33,
reachable again at ~01:37 (connection flapping in short windows; hf_hub's 1/2/4/8 s backoff cannot
survive a drop longer than that). Staging shards are intact and hf upload is resumable, so no
data was lost. Stopped retrying per the blocked-twice rule; owner deciding between an auto-retry
loop and waiting for a stable window. Wave 2 (solve cache, 12.85 GB) not started.

## 2026-11-29 — acoustic-field GUI integration lane

Implemented archive picker + main GUI nav/route, private CPU worker, exact quarter-symmetry cache reuse and portable mesh recovery. See docs/plan/ACOUSTIC_FIELDS_GUI_HANDOFF_2026-11-29.md for file list, validation and merge gates. Parent integrator: register in docs/INDEX.md and docs/CODE_MAP.md (concurrent edits), include existing V3 research viewer dependencies and tests. app.js/data.py left untouched; add design detail links from that lane if desired. Do not restart main GUI port 8765 while it owns work without coordination; integrated test instance at 8770. No git mutations or GPU solves by this lane.


## 2026-11-29  directional-sculpt lane  family registry + rows_bb_v1 replay allow-list (owner-approved)
What I was doing: registering the RX directional-throat family for CMA / metric BO (owner: "set up our solves on CMA so that the Bayesian optimization stuff will run after we have a sufficient amount of CMA solves").
What happened: registering any family edits `grid.py`, and `rows_bb_v1` hashes all of `grid.py`; all 195 saved rows_bb_v1 designs were already refused at `ce140a67`.
What I tried: the owner chose "registry + replay allow-list".
- The dispatch lists moved to `hornlab_search/design/generators/family_registry.py`.
- `cd_backbone_rows_family.accepted_digests()` reads the tool-written `rows_bb_v1_replay_allowlist.json`.
- `tools/geometry/rows_bb_replay_parity.py` rebuilt all 195 saved designs: every mesh byte-identical; 344c and 3ce8 listed.
- New family `directional_throat_v1` (digest excludes grid.py).
What I need decided: nothing now. Whoever edits `grid.py`/`profiles.py`/`throat_hv.py` must re-run the parity tool in the same commit. Never hand-edit the allow-list. Never edit `_directional_throat_v1.py`/`directional_throat_family.py` once CMA rows exist (make a v2 kind).

## 2026-11-29 — owner-approved acoustic-field trace backfill

Owner approved targeted missing trace recovery and policy proposal. Preflight for rolled_pm5 winner a8a92f1786f9 (run 20261126T012130Z-screen-30b545) passes exact original solve hash/frequencies/versions; actual replay not run because GPU lane is locked by dt_A_honly_s1_resume2. New field-backfill GUI action and CLI use exclusive GPU lock, exact mesh, and complex response parity before archive publication. Parent integrator: schedule targeted command when safe, and implement completed-run top-3/favorites/verify capture policy with deduplication; no automatic policy modification or queue mutation here. See handoff doc appended section. 30 focused tests + browser busy refusal pass. Include field_backfill.py/tests and targeted jobs.py/server.py/picker changes in release. No git mutations.

## 2026-11-29 (orchestrator, directional-sculpt lane) owner amendment
- Owner 2026-11-29 (chat): try longer-throat variants (longer section from the compression driver to the waist constriction) and open the CMA bounds. Authorization for widening campaign A_honly bounds: g_dst_h_waist_z_mm hi 48 -> 68, g_dst_h_curv_per_mm hi 0.02 -> 0.035 (curvature was watchdog bound-pinned 3/6 of top 6; wave-1 best screen arm was z 44). Radius bounds unchanged. Applied in tools/geometry/directional_throat_cma_config.py with a dated comment; s1-s3 rows were produced under the older box and remain valid rows of task dt_A_honly__home700_v11cd.

## 2026-11-29 trace coverage planner

New field_capture_plan.py + test_field_capture_plan.py: bounded, read-only default, exact requested/favorite/finished-run top-3 and verification eligibility planner, explicit --execute-limit for sequential exclusive-lock replays. Actual 12 eligible (requested rolled_pm5 winner + 11 favorite variants); 34 tests passed. Scratch plan acoustic_field_capture_plan_2026-11-29.json. GPU ladder sweep still active; no replay launched. Parent integrator: wire automatic future verification capture and post-completion top-three via existing scheduler, include planner/tests in release. See appended GUI handoff section for command and limitations.

## 2026-11-29 14:45 (orchestrator, directional-sculpt lane) cross-lane registry edit observed
- family_registry._added() gained 'sculpted_rosse_throat_family' from another lane (uncommitted at observation time; the directional-sculpt lane did not touch it and will not stage it). tests/test_family_registry_and_directional_throat.py::test_registry_preserves_each_sites_historical_list_and_appends_new_families now fails because its expected tuples lack the new family. That test update belongs to the lane that appends the entry. The directional-sculpt T run below carries this one failure as external-lane attribution.

## 2026-11-29 17:10 (orchestrator, directional-sculpt lane) cross-lane config reuse observed
- night_status attributes a fav008_independent_v_cpu job (v30_deeper_h25, runs/20261129T220823Z-screen-d48fa1, CPU backend) to examples/typologies/directional_throat_2026-11-29/dt_A_diag_s8.yaml - a directional-sculpt config. If that lane is reusing the file, its rows carry the same task identity under a different backend/mesh; the study_cohort single-backend policy will keep them in a separate disclosed group. The directional-sculpt lane does not stage or revert that lane's night; flagging for the BO intake decision (B2).

## 2026-11-29 18:30 (orchestrator, directional-sculpt lane) owner redirect: v2 vocabulary campaign
- Owner paused the WP8 hf10-constraint implementation (cancelled before any commit; spec kept at docs/handoffs/directional_sculpt_2026-11-29/WP8_hf_floor_constraint.md) and redirected to 'running these on the optimizer without so many constraints and parameters locked'. Implemented as campaign A2_v2 in tools/geometry/directional_throat_cma_config.py (family directional_throat_v2, 9 searched g_dt2_* knobs, widest box, V-side null per D-1). configs only via the tool; sigma0 to be set from the preflight recommendation before queueing (9 free keys -> the sigma0 rule forbids 0.25).

## 2026-11-30 11:25 EST - owner-authorized A2_v2 BO-intake tranche (Desktop Commander)
- Queue `runs/nights/dt_A2v2_bo_intake_2026-11-30.yaml` launched detached PID 40460; GPU lock held PID 28192 at 11:25:42. 3 x 40 valid screen budget: s19 width-60 exploration (sigma .117), s20 extension-bearing e40 (sigma .117), s21 e42 refinement (.08). New configs in `examples/typologies/directional_throat_2026-11-29/`; unchanged A2_v2 generator, bounds, brief, mesh, solve, objective, grid. No existing configs edited. No stall/no-gain stop in bounded tranche; refusal threshold .5, min_attempts 30, other safety guards retained.
- Actual prior s17/s18 histories: 29+30 successful rows (88 attempted); not yet a verified deduplicated BO cohort. Preflight exit 0; s21 no-headroom warning accepted as explicit refinement, s19/s20 headroom. Expected in-basin hits 6.67/6.67/28.18. Shape checks exit 0, DOFs 5435/5455/5415, round matching driver, fits envelope; outer shell clearance warnings (inner acoustic surface unaffected). No fresh 64-point box sample; historical same-box results used for launch. Doctor pinned SHAs pass, GPU idle 1137 MiB before launch.
- Owner authorized continuation and B1/B2 work. Parent integrator: coordinate implementation of multi-config identity-safe intake and generated-family pool adapter, v2 task registration, dry-run and actual metric-composite canary before launching BO; no BO execution yet. Keep gates and frozen recipes; do not duplicate live queue. After tranche verify representative finalists and count compatible unique rows, then schedule alternate-parent/extent and Sobol work. No git mutations by this agent.

## 2026-11-30 - directional_throat_v3 rounded crest (Desktop Commander)
New independently versioned C2 mirrored-lobe and transverse quintic Bezier cap, 11 free parameters, 3 configs, reusable config factory. CPU tests 32+7 pass; V2 digest unchanged. EPW8 seed meshes pass; 16 uniform geometry samples 11 valid, 5 refused. Mesh crest still faceted, EPW10/12 build (7906/10860 nodes); EPW16 y=0 topology refusal. No GPU solves started, no git mutations. Read docs/research/typologies/rx_freestanding_2026-11-28/08_ROUNDED_CREST_V3_2026-11-30.md before launching V3; mesh convergence and acoustic A/B required. Registry shared file appended without reverting others; expected registry tuple now covers preexisting fav008 and v3. V3 cohort separate; BO B1/B2 still pending.

## 2026-11-30 - generated-family BO architecture follow-up
Read-only production audit plus CPU diagnostic bridge: production resolver refuses V2/V3, temporary authoritative resolver bridge passes V2 4/4 and V3 2/4 candidates (2 schema refusals), 42.2s/37.05s. Not production-ready: hashes/identity, cohort pooling, metric intake/refit/lineage, pool economy. V3 local geometry Jacobian at S42 condition ~959; crest-radius authority .000144 mm RMS per 1% range vs waist-z .05435 mm. See docs/research/typologies/rx_freestanding_2026-11-28/09_BO_GEOMETRY_ARCHITECTURE_AUDIT_2026-11-30.md and scratch/bo_pointgrid_probe_20261130/. No production BO code or geometry edits this follow-up; no BEM. Senior should challenge cap and compare native smooth parameterization, not discard point grids on BO grounds.

## 2026-11-30 - V4 finite-arc geometry and opt-in BO surface contract
New V4 original nine-knob continuous deformation with finite circular crest at reference station, C2 quintic shoulder and axial window; no V2/V3 modifications. Four seeds and meshes passed (4023–4270 nodes); 32/32 Sobol full geometry pass; local condition 45.3 at R6.35 vs V3 959, ~121x crest authority. Actual BO pool 4/4 via registered surface capability (V4 only), full inner+outer hash, opt-in ranked vector shortlist in existing bo/data.py, seven focused tests pass. Full study identity/metric lifecycle and B1 still open; no GPU solves, no git mutations. Research, code, limits and next steps: docs/research/typologies/rx_freestanding_2026-11-28/10_FINITE_ARC_V4_2026-11-30.md. Evidence and 12 1100px renders scratch/dt_A4_finite_arc_20261130/. Need index/code-map entries on integration commit. Do not activate full V4 BO until intake/lineage/package tested.

## 2026-11-30 - V4 exploration handoff
Six new prevalidated seed configs: E6 s55–58 (192 valid target) + BLD L3/L4b s61/62 (80). RX10c refused reverse shoulder across 24 trial combinations; L2/L4 archived failures; RX28_E6 has 12.7mm driver. Realized H minimum often differs from reference station/opening; see manifest. A2_v2 169/169 unique component parity passes (171 successful rows, 2 duplicates, 49 refusals); formal cohort admission still open. Draft queues and manifest scratch/dt_A4_campaign_20261130/, no live queue launch. Handoff docs/research/typologies/rx_freestanding_2026-11-28/11_CMA_EXPLORATION_METRIC_BO_HANDOFF_2026-11-30.md. Senior to gate fidelity, preflight, then launch real CMA and space-filling studies while fixing BO lifecycle. No old config/kernel edits, no GPU solves, no git mutation.

## 2026-11-30 14:28 ET - targeted hardening review lane (Desktop Commander)
Owner assigned handoff 12. Claiming only generator-family and shape-check skills, START_HERE registration correction and directional_sculpt_rx status correction; no git mutation. Observed B1 changes in study_cohort.py/config_pool.py and V4 surface changes in bo/data.py/family_registry.py; leave those to current owners. Active V4 calibration observed via night_status. No GPU work or active job path source edits. Senior to coordinate shared runtime patches and integration logs.

Targeted hardening lane also claims new disjoint tools/bo_compare/preflight_geometry.py and tests/test_bo_preflight_geometry.py (opt-in bounded CPU probe; no production source changes). Senior to integrate with existing preflight/report after runtime lane tests. B1 review concern: config_pool.py fingerprint currently hashes raw YAML and drops all seed_params; fixed/unbounded seed values and external brief resolution require resolved identity validation, not name/fingerprint alone.


## 2026-11-30 - targeted hardening lane 1 delivery (Desktop Commander)
Read handoff 12 and verified live dirty HEAD 02999343. Claimed only docs and standalone BO diagnostic/test; calibration was still running, no GPU/BEM/mesh jobs launched or touched, no git mutation. Files: .claude/skills/hornlab-generator-family/SKILL.md, .claude/skills/hornlab-shape-check/SKILL.md, docs/START_HERE.md, docs/knowledge/typologies/directional_sculpt_rx.md, tools/bo_compare/preflight_geometry.py, tests/test_bo_preflight_geometry.py. No generator, production solver, registry, scoring or identity source changes by this lane. Integrator owns shared files and index/code-map/CONTINUITY/ISSUES/ACTIVE_STATE.

Preflight command: .venv/Scripts/python.exe tools/bo_compare/preflight_geometry.py --config <yaml> --pool-size 2 (0 for seed only; 2-4 candidates, no refill). Unsupported static capability exits nonzero before DesignSpace.from_config. Seed envelope/throat refusal, ambiguous resolver failure, and empty pool distinguished. No automatic default production gate; passed means cheap checks only. Evidence (stdout fields from fresh runs):
- dt_A2v2_s21: status unsupported; pool_generated 0; elapsed_s 0.002533
- dt_A3_large_crest_s42: status unsupported; pool_generated 0; elapsed_s 0.000014
- dt_A4_finite_arc_s52: status cheap_checks_passed; design_hash ab59492b13e4; surface_hash d142baf3a0accc48c1ce; dimensions 9; elapsed_s 9.460675; pool_status untested (seed-only).
- rf__rect_radial_v7: status cheap_checks_passed; design_hash ea245183b4da; surface_hash b1fa0b3ab558d48c3fde; novel 2/2; elapsed_s 1.297388.
Elapsed probe only, not total startup/load. Package pins in output: mesher 55da4f46d662d8dcd7a9f94a609eeea4009fcd62; BEM 38e5b1f8ca840ebf6351c54611a08fedb1a0750f; BEMPP 8e6910602ece9abb2e9ce0db7a637f4bedf17f53; plots 9e4a6d0dd2ccb6e735dd00233dccccb50d12ed44. Dirty checkout, not proof of clean HEAD.

Tests (single-thread BLAS/OMP, no cacheprovider):
.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_family_registry_and_directional_throat.py::test_registry_preserves_each_sites_historical_list_and_appends_new_families tests/test_family_registry_and_directional_throat.py::test_no_inline_family_tuple_left_at_dispatch_sites tests/test_family_registry_and_directional_throat.py::test_rows_bb_allowlist_entries_are_parity_backed tests/test_family_registry_and_directional_throat.py::test_rows_bb_refuses_unlisted_digest tests/test_klangfilm_hv_digest_pin.py tests/test_cd_backbone_geometry.py::test_existing_kind_digest_is_unchanged_by_rows_kind
........ [100%] exit 0
.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_bo_preflight_geometry.py
....... [100%] exit 0, runtime 13.88s
15 total selected tests, no new skips/tolerance changes; V4 test depends on the other lane's new s52 YAML and surface_contract.py (include both in integration commit), not historical run dirs. Includes actual native/rolled resolution, mixed pool refusal, exact historical hashes, static refusal and failed-stage distinctions. Not whole suite or fresh historical mesh replay. git diff --check for owned tracked docs passed; CRLF conversion warning on knowledge card only.

P0c blocker: evaluator.py _family_geometry_hash still special-cases rolled family; metric_intake.py assigns meta design_hash as geometry_hash; metric_refit.py falls back to design_hash. Distinguish surface identity from recipe hash, propagate/validate through proposal/eval/refit/restart/dedup before opt-in V2 or actual V4 BO. Do not enable V4 simply because a seed or pool passes.

P0d blocker reproduced in concurrent config_pool.py (not edited). Load native__ath_core_v4.yaml, make two in-memory mappings from cfg.family/seed_params/bounds_raw, remove a_deg bound in both, set different names, increment second fixed a_deg by 1, use DesignSpace.from_config(SimpleNamespace(...)), decode identical midpoint vector. Raw fingerprint strips seed_params including fixed values. Exact stdout:
fixed key a_deg 24.2 25.2
fingerprints 0ab0eb8af05917d4d3b4 0ab0eb8af05917d4d3b4
decoded hashes e6f567ee3fe1 de1f9629e78f
REPRODUCED: raw pooling fingerprint does not protect non-searched seed values
This proves fingerprint alone insufficient, not that downstream admission accepted the wrong rows. Retain fixed/unbounded seed values; resolve relative brief paths, generated recipe/digest, effective bounds/transforms/order, backend/fidelity/policy and exact row provenance. Native intake currently allows both names without requiring equal catalog/score config_name; metric intake still uses single cfg.name. Test real conflicting provenance, held-out seed, historical identities, and fixture-based same-task admission before reporting counts. 169 A2_v2 raw successes not yet certified admitted. Keep legacy default.

P1/P2 remaining: geometry_effects.py's monotone full axial assumption and parameter_activity.py's native param_get path are unsuitable for arbitrary directional rollback grids. Reuse existing scoped forward station/consistent surface correspondence + CROWE Jacobian, finite-difference step sensitivity and synthetic null/collinear tests; no automatic knob pruning. Existing scratch V3 evidence is local condition ~959 and crest RMS .000144 mm per 1% range vs waist z .05435; V4 local condition ~45.3, not global or acoustic. mesh_region_audit nearest-grid role residual is assignment diagnostic, not geometric approximation; check_sculpted_mesh_fidelity already uses VTK nearest wall triangle (one-sided discrete samples, either wall); extend it and region audit with explicit crest station mask, actual edge quantiles, sampled-surface provenance, unknown coverage, not a new mesher. No geometry/mesh diagnostics or report code modified in lane 1. Existing generator skill now links new preflight. Integrator to wire optional capability/identity/cohort/authority/mesh status into optimizer_evidence once lanes 2/3 validated. Keep code patches separate and reversible. No jobs, staged files, commit or push.

## 2026-11-30 15:30 ET - owner continuation of targeted hardening
Owner requests continue until complete. BO config_pool/data/study_cohort unchanged since 14:24; evaluator/metric_intake older. Claiming bounded BO-only identity/pooling fixes and tests, then disjoint read-only geometry/mesh/report tools. Please avoid simultaneous edits to these files; no registry/kernel changes, no git operations. Live V4 CMA remains untouched. No acknowledgment channel to other local agents beyond this shared append-only log.

### 2026-11-30 15:35 EST - directional V4/V5 senior owner (Claude session hrns-11)
- B1 multi-config pooling: I added `hornlab_search/bo/config_pool.py` (v1), `study_cohort --config` repeatable, and a
  set-membership check in `bo/data.py::build_native_training_set`. At 15:33 another writer upgraded config_pool to
  schema v2 (resolved-task fingerprint, source sha pins, `validate_cohort_pool`). Kept as-is (strictly better).
  OPEN for that writer / integrator: `bo/data.py` lines ~510-521 still call `fingerprint()` directly; switch them to
  `validate_cohort_pool(payload["cohort"], config_path)` so the source pins are enforced. Cohorts built before 15:33
  (runs/dt_bo_cohorts_2026-11-30/a2v2) carry a v1 proof and must be rebuilt; they fail closed today.
- CMA s55 (V4 E6) stopped by the bound-pin watchdog at 30 valid: top 6 at the V4 kernel floor crest radius 3.175 mm
  (kernel-enforced, cannot widen). Treated as a genuine signal (8 kHz J prefers the sharpest crest; consistent with the
  calibration J-vs-R trend). Resumed in night dt_A4_e6_cma2 with job-level `pin_ignore: [g_dt4_crest_radius_mm]` only.
- New identities this pass: directional_throat_v5 (true waist, variable fillet) and directional_parent_v1 (unmodified
  parent control for matched baselines); appended to family_registry `_added()`; registry test tuple updated.


## 2026-11-30 - targeted hardening publication follow-up (owner-authorized)

Isolated patch from 80b67848. Local integration head 02999343 is nine commits ahead and imports untracked sculpted_rosse_throat_family.py; integrator owns missing module/tests and clean-checkout verification. No unrelated runtime, queue, dataset or active-state changes published.
Earlier config-pool-v1 collision: fingerprint 0ab0eb8af05917d4d3b4 for fixed a_deg 24.2 vs 25.2; decoded hashes e6f567ee3fe1 and de1f9629e78f. Concurrent config-pool-v2 retains fixed values/resolves policy; six focused tests passed including regression. Full cohort/lifecycle not approved.
Follow-up command (single-thread OMP/BLAS/MKL/NUMEXPR/VECLIB):
.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_bo_preflight_geometry.py tests/test_bo_preflight_geometry_v4.py tests/test_bo_config_pool.py
..............                                                           [100%]
Exit 0 (16.47 s). Seven portable tests shipped, one actual V4 test kept local with provider/YAML, six other-lane pooling tests excluded. Eight prior registry/digest tests passed. No new skips, BEM, global policy changes or full-suite/clean-install claim.
Local V2/V3: 0 generated, probe elapsed 0.002533/0.000014 s; V4 seed only 9.460675 s, design ab59492b13e4 / surface d142baf3a0accc48c1ce; rolled 2/2 1.297388 s, design ea245183b4da / surface b1fa0b3ab558d48c3fde. Dirty-checkout measurements, not release certification.

## 2026-11-30 - targeted hardening continuation closeout (integrator review required)
- P0d: config-pool-v2 fingerprints resolved brief, mesh/solve, bounds, fixed values, generator identity; source YAMLs individually pinned and revalidated in native + metric intake. Two-config fixture with held-out run passed. All five A2v2 configs same strict fingerprint d3668f2284a5fe8f14f7. Old runs/dt_bo_cohorts_2026-11-30/a2v2 cohort v1 proof refused (do not relabel). Read-only 169/169 source/catalog/replay/shard/design hash consistency checks in scratch/targeted_hardening_20261130/a2v2_locator_audit.json; these are provisional, not final BO admission. Full fresh surface replay and held-out component validation still required.
- P0c: structured grid recipe serialization, surface identity carried through metric intake, artifact, proposal/evaluation, persisted result, refit and restart; legacy native/rolled routes retained. Explicitly unsupported rows families now fail before study pool generation. V2 isolated temporary provider opt-in and V4 actual provider seed tests passed: V2 e943f1ec838989c607e0 / V4 d142baf3a0accc48c1ce. Registry not edited; senior to decide V2 opt-in after full mesh/production canary and review. No actual V2/V4 adaptive BEM canary; synthetic model/refit tests are not one.
- P1a: existing geometry_effects + CROWE Jacobian tool extended for directional forward law, two finite-difference steps, refused-column accounting, relative SVD and pair cosine. S42 V3 crest RMS .00014413366 mm/1% vs V4 S52 .017465524; sampled H minima 13.3976 at z22 vs 11.9813 at z30. Local-only, distinct laws/bounds; no automatic pruning. V5/other new adapters not certified. Multiple-start and matched mesh/acoustic sensitivity still open.
- P1b: check_sculpted_mesh_fidelity optional physical H-side crest mask + actual edge quantiles, reference/mesh SHA. V4 S52 existing mesh, z15-55 mm phi<=20deg: 126 triangles; edge p50 3.4298/p95 4.1719 mm; inner sampled crest p95 .194816/max .239956 mm; outer max .288669 mm. One-sided nearest wall, not correspondence, continuous tolerance or acoustic convergence. Existing inspection packet/render integration and matched refinement study remain open.
- P2: optimizer_evidence --diagnostic attaches precomputed hash-pinned diagnostic JSON; report generated scratch/targeted_hardening_20261130/report. No dispatch. P1c acquisition economy intentionally deferred until identity gates and matched profiling; ranked shortlist existing tests pass. No solver/default/queue edits, no registry/kernel edits or git mutations by this lane. Senior owns integration, index/code map and published claims.
- Tests in canonical checkout: 46 pool/cohort/rolled passed; 30 metric training/artifact/intake passed; 25 study/model/refit passed in sanctioned ../oc-wt/bo-study/bayes-venv with PYTHONPATH canonical checkout (BoTorch 0.18.1 / GPyTorch 1.15.2); 14 cohort + optimizer evidence tests passed; 3 geometry diagnostic fixtures passed; 9 closed-surface/V4 tests passed. Initial model test run in base venv failed because optional gpytorch missing; rerun in sanctioned env passed. One new fixture corrected to use actual catalog-format identity tokens and artifact loader return contract. No new skips or tolerance relaxations. Full clean checkout suite not run. All results local dirty checkout only; no claim of release readiness.


## 2026-11-30 16:50 ET - continuation gates (Desktop Commander)
GPU occupied by dt_hf_v4_sweep; CPU only, capped threads, no queue or registry edits. Claiming prior BO intake/cohort/refit files for small safety fixes and a disjoint bounded shortlist diagnostic. metric_bo_loro.py belongs to other lane; read existing result, do not edit. Isolated V2 replay via temporary process-only opt-in; no production approval implied. Initial audit stopped own PID tree after 20 provider executions to profile repeated fixed-parent work; no output cohort published.

## 2026-11-30 - Collaborator handoff candidate (Desktop Commander)

- Published a separate candidate branch `task/00-collaborator-handoff-2026-11-30` at `c04ba376f1ce37e0837e83b55ffd7a626c06ebe4`; draft PR #79 against main. Canonical branch/HEAD 02999343 unchanged; original nine commits remain local, active queues untouched. Candidate incorporates their committed tree with missing registered sculpted R-OSSE throat provider/fixtures, PR #78 CI/tooling, portable system paths and field GUI beta/diagonal view. Three governance-document conflicts resolved in candidate; skills mirror regenerated. Candidate deliberately excludes ongoing V3-V5, new directional BO lifecycle, findings/favorites/roll lane and PR #75/#77.
- Candidate source-checkout tests: 113 passed, 8 skipped, 1 deselected in 14.53s; param catalog check passed; hooks passed. Fixed study-only refusal before local parent archive IO in candidate tools/geometry/directional_sculpt_throat_bank.py; integrate that fix later. Full candidate CI, clean dependency installation, data restore and actual GPU trace backfill remain gates; no main merge.
- Local uncommitted work by this session: config_pool.py repo-relative source proof and test_bo_config_pool.py relocation/tamper regression; original absolute v2 proofs still validate locally. Focused pool/cohort/lifecycle tests 12 passed in 54.54s. Not included in candidate because new BO lane is not promoted; parent integrator owns eventual commit. Read candidate docs/guides/COLLABORATOR_HANDOFF_2026-11-30.md. No active solve or data files changed.

## 2026-11-30 - targeted hardening: V2 offline gates completed experimentally

- Fresh prepare (not relabelled old cohort): scratch/targeted_hardening_20261130/a2v2_surface_cohort/{catalog.csv,offline_scores.json,audit_context.json}; 169/169 exact_complete, 169 unique closed-surface hashes, metric selection ok, zero selection exclusions. 49 source rows excluded for failed/incompatible version/backend/fidelity; 54258 unrelated/missing-config records excluded; no competing dependency-grid-brief groups. Portable config-pool-v2 fingerprint d3668f2284a5fe8f14f7; replay SHA256 16f183aafc8276aabce711c2989df56de9837187f37d6815520475b8a79d57ae. Temporary process-only V2 provider registration, exact-input parent-grid cache with defensive copies; exact seed inner/outer arrays and metadata parity. 169 real provider executions, 508 cache hits, 315.43 s. No production registry edits or skipped geometry descriptors/guards.
- Independently recomputed actual catalog identity, stored design hash, exact replay/recipe identities and component parity for 169/169. Diagnostic model built from already surface-replayed rows using bound-normalized saved knobs (no clipping); not a second complete production select_offline_metric_cohort/snapshot/package run. Fresh five-run LORO reused other lane's fit/holdout code via process-local loader replacement, actual surface hashes for dedup, no source edit to metric_bo_loro.py; output a2v2_surface_loro/loro.json. Scalar vs composite MAE .0450543/.0448625, RMSE .0715217/.0700281, Spearman .981761/.982798, top-decile recall .647059/.764706, 95% latent coverage .917160/.881657. Exactly reproduced older validation. Both retrieve overall best measured J=7.01664377. CMA trajectory distribution, not random global holdout. Composite offaxis_smooth_j coverage .887574; do not claim calibrated uncertainty or prospective superiority.
- P1c first bounded diagnostic: scratch/targeted_hardening_20261130/ranked_pool_benchmark.json and benchmark_ranked_pool.py. Real 169-observation GP fit 2.63 s; seed17, same four Sobol active vectors, frozen qLogNEI scores, full pool 4 generated/2 schema-refused/2 accepted 20.569 s, ranked 1 generated/1 accepted 11.012 s + .154 s ranking. Identical winner 01966c1113e27850c451, score -41.7740125618. About 46% elapsed reduction in one small benchmark; no production policy switch, independent MC redraw, multi-seed distribution or mesh/BEM measurement. Profile original V2 build 2.466 s: unchanged parent-grid build 1.163 s, detailed describe .980 s. Future cache proposal must prove exact parity across diverse parents and mutations before production use.
- Additional guards: config_pool.record_catalog_mismatches re-derives record identity using canonical catalog helper; strict multi-config/closed-surface intake compares record, replay and catalog, run allowlist, recipe and explicit surface hashes. Prepared closed rows carry surface stamps, refit preserves stamp and refuses unproved closed artifact rows. Before backend, registered-family proposal must have exact design/geometry hash and vector matching reconstructed recipe. Verify/audit finalists now carry measured screen design_hash. Closed pool preflight rejects mounted/non-quarter route. Legacy routes untouched except carrying measured design hash into verification candidate.
- Tests: 51 passed in sanctioned bayes-venv (pool, metric training, cohort/metric intake, evaluator, refit, new pre-call refusal); additional measured-finalist hash regression passed. Initial new-test import typo fixed; no relaxed tolerances or added skips; pytest returned 0. diff --check clean for changed tracked files (CRLF warnings only). No full clean-checkout certification.
- Remaining: integrator to review/register V2 and integrate local patches; production strict full intake/frozen package canary not executed; V2 config has embedded brief, ensure explicit matching brief pin rather than unrelated default in snapshot builder. Actual GPU canary and matched fine-crest mesh acoustic comparison are still gated by live HF sweep and owner/senior lane authorization; no new solves dispatched. Broader ranked benchmark and production integration deferred. No git mutations in this lane; shared governance/index/code map updates owned by integrator. All local diagnostic processes completed; scratch evidence is local/ignored.

## 2026-11-30 - Lane A (calibration adapter) notes for parent/other lanes

Landed `hornlab_search/system/calibration.py` to the frozen interface plus the value-level
`SourceBasis.compatible_for_sum_with` fix. Two requested changes and one cross-lane integration
item, all in files this lane does not own:

1. `hornlab_search/driver/compression.py:286-290` docstring vs code (verified numerically in
   `tests/system/test_calibration.py::test_trace_drive_velocity_parity_and_complex_pressure`, not
   edited here): the additive note calls `p_axis_pa` "complex Pa per volt RMS", but `drive()` returns
   Pa at the requested `volts_rms` (`p_axis_pa(2.83)/2.83 == p_axis_pa(1.0)`). Exact requested change:
   replace "``p_axis_pa`` (complex Pa per volt RMS at ``ref_distance_m``" with "``p_axis_pa`` (complex
   Pa at ``volts_rms`` and ``ref_distance_m``" in the `drive()` docstring. The calibration bridge
   divides by `volts_rms` explicitly and records the discrepancy in its ledger; no behaviour change
   is requested. `|throat_velocity_mps_complex| == throat_velocity_mps` exactly (parity holds).

2. `hornlab_search/system/boundarylab/bl_results.py:178` declares the `V_rms` basis as
   "2.83 V voltage reference" while `contracts.SourceBasis.per_input == "V_rms"` documents Pa per
   1 rms volt: the same literal means Pa/2.83 V for a Boundary Lab import. The reader does not
   surface `diagnostics.transducer_reference_voltage_v` (present per frequency in every real case;
   2.83 in `hf_overhang_2026-11-22`). Calibration records resolve this explicitly
   (`provenance["voltage_reference_v"]` is required for a `V_rms` channel and is divided out;
   `reference_v_rms` must be exactly 1.0). Optional additive follow-up for the parent: add
   `data_quality["voltage_reference_v"]` (single consistent value, else None + note) in
   `read_bl_headless_result` so callers do not have to read the per-frequency JSON.

3. Lane C integration: `tests/system/test_gui_hw_dsp.py::_stub_calibration` (line 132) injects a
   placeholder `hornlab_search.system.calibration` because "Lane A has not landed". Two of its tests
   (`test_a_validated_record_unlocks_the_labelled_cpu_sum` line 195,
   `test_preview_never_invokes_a_solver_or_a_subprocess` line 238) now fail. Cause is NOT the new
   adapter: the GUI preview defaults to `observation:probe:on_axis`, whose `distance_m` is None, so
   `combine` refuses with "missing distance declaration on at least one field" even under Lane C's
   own stub (reproduced with the stub only, no Lane A code). Requested change: Lane C should drop the
   stub and either use a polar domain (distance 2.0) for the calibrated preview or define the probe
   frame's reference distance before asking for a physical sum. Not touched by this lane.
- Correction to item 3 above (same day, 2026-11-30): after Lane C updated `gui/data_hw_dsp.DEFAULT_PROBE`
  to `observation:probe:on_axis_2m`, the full `tests/system` run is green again (603 passed / 11 skipped
  / 0 failed). Item 3 is closed by Lane C; the root cause recorded there (probe domain with no declared
  reference distance cannot support a physical sum) still applies to any future probe-domain sum.

## 2026-11-30 23:55 ET - V11 reconciliation P0 (common evidence ledger) - integrator action needed
- Input: scratch/HORNFAB_SENIOR_V11_RECONCILIATION_HANDOFF_2026-11-30.md. Record: docs/research/typologies/rx_freestanding_2026-11-28/17_V11_RECONCILIATION_P0_2026-11-30.md (sec 7 = lane files + requested shared-doc edits).
- CPU only; GPU lock held by the ATH benchmark lane (M2, then stageB_screen) - not touched. No scorer/brief/registry/queue/size-policy change.
- New: tools/analysis/v11_evidence_ledger.py (+ tests/test_v11_evidence_ledger.py, 16 offline); corrected tools/analysis/compact_replay.py + compact_ab_compare.py. Tables: docs/evidence/v11_common_ledger_2026-11-30/. 61 + 144 focused tests passed.
- Ledger: 514 configs, 10 883 rows, 8 318 replayed; canonical parity 3566/3566; all 20 handoff J values reproduced.
- NEW COHORT (same inline-brief bug class): examples/typologies/cd_explore_2026-11-25/klangfilm_r1..r6 + klangfilm_core_beak_cohort (7 runs, 2026-11-26) ran a 700 Hz top-level target under the 900 open115 label/CD block. Native J = hybrid identity. Please open an ISSUES item and decide whether test_inline_brief_target_consistency.py should list them as known mismatches.
- Corrections recorded (docs 13/14/16 left unedited): piston 2 asin(1.6/ka) is -2.95 dB not -6 dB (true 12in/10in -6 dB widths at 1.2 kHz 82.6/104.8 deg); w08 not lowest load; LW/SPDI 0.2 dB not a hold criterion; handoff table mixes EPW8/EPW12 (mrnp01 EPW8 = 3.9070).
- Request: wire `python -m tools.analysis.v11_evidence_ledger --check-config CFG [--legacy-exception REASON]` into queue admission.
- Follow-up (same day): the optional surfacing proposed in item 2 is now implemented additively in
  `bl_results.read_bl_headless_result` — `data_quality["transducer_reference_voltage_v"]` (single
  value only when `..._status == "consistent"`), `..._status` ("absent"/"partial"/"consistent"/
  "inconsistent"), `..._by_frequency` (aligned list) and `..._source`; a partial/inconsistent
  declaration adds a provenance note and never yields a single value. `calibration._voltage_reference`
  consumes it as the default, refuses partial/inconsistent even with an explicit override, and refuses
  `CALIBRATION_REFERENCE_CONFLICT` when an explicit value disagrees. No BL schema change, no existing
  key's meaning altered; `BLResultProvenance` untouched.

## 2026-11-30 — Lane C (crossover/DSP) blocked item + closure of the GUI-preview item above

- **Closure.** The two `tests/system/test_gui_hw_dsp.py` failures noted above are closed. The stub
  is gone: the preview tests now build a real `hornlab_search.system.calibration.CalibrationRecord`
  and go through the real `validate_calibration` / `apply_calibration`. The committed BL headless
  fixture's probe points are not equidistant (`domains.npz` `d0002_c_0000` radii 3.0/0.218 m), so
  `bl_results` derives `distance_m = None`; the test copies the fixture to `tmp_path` and scales those
  points to one 2 m radius, which is what a real solve declares. No production behaviour changed and
  `DEFAULT_PROBE` was already `observation:probe:on_axis_2m`.
- **Requested change (blocked, `system/dsp.py` is not Lane C's file).** `dsp.filter_bank` returns
  `{"horn", "woofer"}` but nothing in the contract layer maps an excitation id
  (`vented/voltage`, `excitation:horn`, any future port) to that channel. `reference._channel_for` is
  private, so `system/crossover_study.py` carries a small public `channel_for_excitation(name)` and
  `gui/data_hw_dsp.py` imports it. Requested hunk: add to `system/dsp.py`
  ```python
  def channel_for_excitation(name: str) -> str:
      low = str(name).lower()
      if "horn" in low: return "horn"
      if any(t in low for t in ("woofer", "voltage", "driver", "vented")): return "woofer"
      raise contracts.SchemaError(f"unrecognised excitation {name!r}")
  ```
  and have `reference._channel_for` delegate to it; then Lane C's copy can be deleted. No behaviour
  change today (the two implementations agree); the duplication is only a divergence risk.
- **Real-case path exercised end to end (CPU only).** `system/crossover_study.run_case_study` was
  run on both 2026-11-22 cases through Lane A's adapter with declared unit-scalar APPROXIMATION
  records (per probe domain, as A binds a record to its domain). Artifacts:
  `system_runs/system/crossover_study_2026-11-30/`. The records there are a *demonstration*
  (unit transfer, quality APPROXIMATION), not a derived calibration; replace them with A's real
  records when available — the reports are relational and do not print absolute SPL either way.

## 2026-12-01 - Lane B: `reference prepare --dry-run` mutates the store; GUI stage `root` default missing

- **Blocked on `system/boundarylab/stage.py` (not Lane B's file).** `prepare --dry-run` sets
  `run_now=False`, but `_stage` calls `provenance.new_case_dir(...)` (which `mkdir`s) *before*
  its `if not run_now: return` (`stage.py:226-235`, `provenance.py:75`). A dry run without
  `--case-dir` therefore creates one empty case directory under `<out>/system/<experiment>/`.
  It does not start the BL runner or a solver and writes no manifest/record. Requested hunk:
  move the `new_case_dir` call after the `if not run_now` branch (a placeholder case dir in the
  dry spec is enough), so `--dry-run` creates nothing.
- **Blocked on `system/reference.py` / `system/cli.py` (parent-owned).** The CLI documents
  `--root` as "default: probe", but `reference.prepare` raises `REFERENCE_BL_ROOT_MISSING: no
  Boundary Lab root supplied` when `root is None`. The GUI stage verb never passes `--root`, so
  a GUI stage job fails before the spec is built. Requested hunk: when `root_value is None`, use
  `probe_boundarylab().verified_root` (raise with `probe.status` if absent), or make
  `cli._cmd_reference_prepare` pass the probed root. Evidence: the two packet `--pose` argv
  dry-runs exit 2 without `--root` and 0 with `--root C:/Users/hunte/Github/boundary-lab`; the
  pose is accepted verbatim (README `system_runs/stage_plans_2026-11-30/README.md` section 4.1).

### 2026-12-01 — Lane C correction: the unit-scalar demo records are withdrawn and now refused

- The `calibration_records/` directory I wrote on 2026-11-30 (unit-scalar `user_complex` records,
  |T| = 1 at every frequency on both channels) was **wrong as a study input** and has been deleted.
  It is a today-only sprint artifact, not historical data. Symptom it produced: in-band ripple fell
  monotonically toward the most negative scanned gain, so the "min-ripple point" sat on the scan
  edge (g = -6 dB of {-6,-3,0}) and was reported as a best point. The two real reports were
  regenerated from Lane A's real records and now carry `GAIN_EDGE_PINNED`, `best_point: null`, and
  the measured required level offset per crossover.
- Guard added in `system/crossover_study.run_case_study`: a record whose **every** channel transfer
  is frequency-flat raises `CROSSOVER_CONSTANT_TRANSFER_REFUSED` unless the caller passes
  `allow_constant_transfer=True`; the opt-in is only for a deliberate sensitivity study and its
  optimum must not be quoted. The default gain grid is now the full `DspRanges.gain_db_range` at
  1 dB steps (195 points), not three hand-picked levels.
- Integration fact worth knowing: Lane A binds a `CalibrationRecord` to its observation domain
  (`identities.domain_id`), so a multi-probe study needs one record per probe. `run_case_study`
  therefore takes either one record (on-axis only) or `{probe label: record}`, and records the
  skip reason for any probe without its own record. When a case has no stored record set, the CLI
  calls Lane A's own `build_record(case_dir, domain_id)` from
  `docs/evidence/horn_woofer_system_2026-11-30/replay_calibration.py` (`--record-builder`); it never
  derives a transfer itself.

- **Update 2026-12-01 (Lane B).** `system/boundarylab/stage.py` is a Lane B file; the reorder
  above is implemented and tested (`run_now=False` now validates the case path and creates
  nothing; a dry run against an occupied dir is refused; the non-dry path is unchanged).
  `reference.prepare(root=None)` now probes and resolves `C:/Users/hunte/Github/boundary-lab`,
  so the `--root` request above is also resolved in the current tree. No request remains.

### 2026-12-01 (later) — Lane C: two report claims withdrawn, references stated, slope windows guarded

- **Withdrawn:** "required gain at 1000 Hz −14.5 vs −20.5 dB (6.0 dB placement sensitivity)". That
  column was the gain minimising the *summed* in-band ripple (per-case shape/phase optimum), not a
  level requirement, and it is not comparable across cases. It is now reported as
  `ripple_optimal_gain_db_horn` with `ripple_optimal_comparable_across_cases: false`.
  The comparable quantity is `channel_level_offset_db` = 20log10(mean|H_horn·F_hp| / mean|W_woofer·F_lp|)
  over [fc/2,fc]+[fc,2fc], both channels in the calibrated Pa per 1 V_rms basis; measured
  +17.30 / +19.07 dB at 1000 Hz (1.77 dB apart, consistent with the raw 16.34 / 17.42 and with the
  parent's independent check), with `balance_gain_db_horn = -offset` outside `DspRanges`.
- **Withdrawn:** the numeric acoustic slopes (−2.07 / +4.05 dB/oct). `_acoustic_slopes` now fits only
  `fc/2..fc` and `fc..2fc` and returns `UNAVAILABLE` with `SLOPE_WINDOW_EDGE` (window not strictly
  inside the declared band), `SLOPE_WINDOW_NULL` (a null-masked stored sample inside the window) or
  `SLOPE_WINDOW_SPARSE` (<3 samples). At both real cases every fc=1000 row is `SLOPE_WINDOW_EDGE`
  (HP) / `SLOPE_WINDOW_NULL` (LP, the 1899.1 Hz bracket of the 2081 Hz dip). The
  "electrical LR4 is not an acoustic LR4" point stands without a number.
- Report wording fixed: "17 stored response samples; no interpolation in the recombination" is now
  separate from "calibration transfer: bounded_linear_complex (log10_hz), 12 transfer samples -> 21
  response samples, band 500–2300 Hz", with the out-of-band samples (400 / 438.4 / 480.4 / 2500 Hz)
  listed as refused. The 1077 Hz null stays a bracketed 1000/1096 location, never interpolated to a
  shape.
- Recorded, not fixed: case 2's records come from Lane A's builder because the stored `index.json`
  covers only case 1 and a record is refused for a foreign `case_dir`; the report header says so and
  notes Lane A could emit a per-case index if both lanes agree.

### 2026-12-01 (owner decision) — Lane C: the study CLI now reads its gain range from the spec

- `crossover_study.main` gained `--spec PATH` (default `examples/systems/two_way_80x50_700_research.yaml`)
  and builds `DspRanges` from that spec's `dsp` block via `contracts.parse_system_spec_dict` (no new
  schema, no second parser). Missing/invalid spec => `SchemaError("CROSSOVER_SPEC_MISSING" /
  "CROSSOVER_SPEC_INVALID")`, printed and exit 2 — never a silent fallback to the code defaults.
- `run_crossover_study(..., ranges=None)` / `run_case_study(..., ranges=None)` keep the
  `contracts.DspRanges()` defaults, so library semantics are unchanged; only the CLI reads the spec.
- Grid ceiling: the CLI computes `max_points` from the declared grid (5 fc x 31 gains x 3 delays =
  465 for the widened [-30, 0] range) so nothing is truncated; `--max-points N` smaller than the
  grid refuses with `CROSSOVER_GRID_TOO_LARGE` instead of dropping points. The library default stays
  400.
- Both real cases now have an *interior* optimum (no `GAIN_EDGE_PINNED`): 21700 `xo800|LR4|g-21|d-0.5`
  ripple 0.377 dB (offset match 0.19 dB, and one admissible row at `xo900|g-21|d-0.5`); 36576
  `xo800|g-18|d-0.5` ripple 0.42 dB, with the ripple optimum 4.85 dB above its level offset (shape/
  phase sets that minimum, not level). Reports state the spec path, `spec_id` and scanned range.

### 2026-12-01 (robustness) — Lane C: one refused case no longer aborts the case run

- `crossover_study.main` isolates each case: `DataQualityError`/`IncompatibleBasis`/
  `PhaseUnavailable`/`SchemaError`/`ReferenceError` from one case are recorded as
  `{case, refused: true, token, samples_in_band, stored_frequencies, band_hz, records_source,
  reason}` and the loop continues. A bare `Exception` is deliberately NOT caught (a real bug still
  surfaces; covered by a test).
- Refusals go to `case_refusals.json` in the out dir AND to `pairing_funnel.json` as
  `case_refusals` + `case_run` (`studied` / `refused` / `exit_rule`), and appear in
  `pairing_funnel.md` under "Case run (per-case isolation)".
- Exit rule (in `--help`, the CLI banner and every CLI study report header): 0 while at least one
  case produced a report, 1 only if every case was refused. A refusal record also flags
  `stale_report_present` when an older report with the same case suffix is still on disk, so the
  stale file is visible rather than silently trusted; reports are never deleted.
- `band_slice` is unchanged (its refusal is correct). Fixed en route: `_rank` no longer assumes the
  `xo_ripple_db` axis exists (a case whose masked band is too sparse for some fc now reports the
  axis as omitted instead of raising `KeyError`).
- Verified on the four-case set: 3 studied (21700, 36576, 64500), 1 refused
  (`64112`: CROSSOVER_BAND_INSUFFICIENT, 3 stored samples in 500–2300 Hz), EXIT=0.

## 2026-12-01 02:15 ET - horn improvement night closeout (doc 18) - integrator action needed
- Record: docs/research/typologies/rx_freestanding_2026-11-28/18_HORN_IMPROVEMENT_NIGHT_2026-12-01.md (sec 7 = files).
- Owner rejected the OSSE fold/morph/twinray/petal horns (no research basis for 80x50 home prints); staged metric_bo_release_2026-12-01 night is PAUSED (runner alive, idle) pending owner cancel/retarget - do not unpause without the owner.
- New brief room_400box_80x50_hconst_hf1440_v11cd_2026-12-01 (H 75-85 from 900, V 45-55 from 1.5k, constancy, cov x2) - new score identity, replay-validated; register if adopted.
- New family sculpted_rosse_dir_v2p_throat_v1 (H-only throat waist on frozen v2p); family_registry._added() appended; registry test lists appended (documented pattern); 12 new tests.
- Result: gentle waist removes the 6-10 kHz H droop on v04/v07 (71 -> 80-81 deg), verified 4-16 kHz; 1.37 kHz dip and 12-16 kHz narrowing remain (see doc 18).
- Private --runs-dir relocates runs/.gpu.lock (gpu_lock runs_root) -> concurrent-lane overlap risk; night jobs should use the default runs root or the lock should be repo-global (code owner decision).

### 2026-12-01 (integration) � frontend lane: horn+woofer GUI integration pass

Cross-lane edits, called out because they are outside the frontend file list in
`docs/handoffs/HORN_WOOFER_GUI_INTEGRATION_2026-12-01.md` �2. Both were required to make a real
workbench reachable; both are small and additive, and neither loosens a gate.

- `hornlab_search/gui/data_hw_dsp.py` (Lane C, handed back at the end of its sprint): **the sum was
  unreachable even with a valid record.** `hw_dsp_preview` validated the *full* solved grid against a
  record whose `validity_band_hz` is narrower, so `validate_calibration` refused every real case with
  `CALIBRATION_OUT_OF_BAND` (the 2026-11-22 cases are solved over 400�2500 Hz, their records declare
  500�2300 Hz) � the documented "no path to load a matching record" was in fact two defects, and the
  second one survived loading a record. Added `band_view(response, band_hz)`: a pure column
  selection that DROPS out-of-band samples (no interpolation, no extrapolation, input untouched),
  requires at least one in-band sample, and returns the dropped frequencies. The preview now narrows
  the response *before* validating, so per-channel curves, the total and the reported grid stay on
  one honest grid, and `labels.band_restriction` lists what was dropped. Deliberately NOT
  `crossover_study.band_slice`: its =4-sample floor is a study rule, and applying it would cost the
  per-channel charts on a sparse case (an existing test pins that the charts survive a bad band).
  `tests/system/test_gui_hw_dsp.py` still passes unchanged (10/10).
- `hornlab_search/gui/server.py` (parent): five read-only GET branches under `/api/hw` �
  `calibrations?case=`, `poses`, `plans`, `steps?case=`, `studies`, `study?file=&point=`,
  `study-compare?files=` � plus POST `hw/stage-preview`, and `hw/dsp-preview` now accepts
  `calibration_id` and resolves it server-side. No existing branch was changed.

New, additive, no owner conflict: `gui/data_hw_calibration.py`, `gui/data_hw_assembly.py`,
`gui/data_hw_study.py`, `tools/system/build_calibration_records.py`.

Open for the parent/owner (not fixed here):
- the GUI stage argv still has no field for `candidate_id`/`screen_id`, so a staged case's link to
  the screen it came from is not persisted by the stage command. Traceability is recovered
  *downstream* by joining the case to a `system.stage_plan_v1` packet on exact pose geometry id +
  driver diameter + port area (implemented, exact, and shown on the case page) � but a case staged
  without a stored packet remains unjoined, which is why the new case page says `not_recorded` rather
  than guessing.
- the GUI mesh allow-list (`<store>/system/ref_case/horn_full/*/mesh.msh`) still excludes packet 3's
  mesh, so that packet is CLI-only by policy; the pose list reports the exact reason.
- `p2_illegal_dz000.json` in `system_runs/poses_2026-11-22/` carries `legal: true`, `ok: true`,
  `clearance.status: PASS` and the placeholder `geometry_id: "ILLEGAL-TEST-ONLY"`. The stage backend
  refuses it for the geometry-id reason (correct), and the new pose catalogue refuses it for the same
  reason, but the file's own flags are stale and will mislead anyone reading them directly.

## 2026-12-01 09:55 ET - handoff for the next agent: compact R-OSSE v2p mechanisms (doc 19)
- START HERE for compact home-horn work: docs/research/typologies/rx_freestanding_2026-11-28/19_HANDOFF_COMPACT_ROSSE_MECHANISMS_2026-12-01.md (geometry map, mechanism effects, finalists, process lessons, files, next steps).
- Mid-body wall-angle study done (9 screens): hypothesis not supported for the 1.26-1.6 kHz dip core; flank 1.7-2.25 kHz improves at a 3-4 kHz cost. New family sculpted_rosse_dir_v2p_midbody_v1 registered; 12 tests.
- rear_res_factor 4.0 adopted as the default for this lineage only (family card); global default unchanged.
- metric_bo_release_2026-12-01 stays PAUSED (owner: do not resume).

## 2026-12-01 HF16K throat mechanisms: correction — US6059069 is Peavey/Hughes 'Loudspeaker waveguide design', not JBL, and does not tie top end to phase plug
- Affected: `rx_freestanding_2026-11-28/19_HANDOFF...` sec 5 and `docs/evidence/v04_hthroat_2026-12-01/README.md` ~L65. Both should cite Makarski/Behler for the driver-transition-frequency limit (KH-017) and remove the false JBL/phase-plug attribution.
- Makarski papers + thesis now local (gitignored) under `docs/research/typologies/hf16k_throat_mechanisms_2026-12-01/sources/`; see KH-017/018/019.
- Three mechanisms program (WP0 complete): driver-exit HOM model, modal bracket for round 36 mm exit, and QT construction details. See `docs/research/typologies/hf16k_throat_mechanisms_2026-12-01/README.md` (start here) and `01_RESEARCH_RECONCILIATION.md`.

## 2026-12-01 HF16K: two owner questions (from 07_HANDOFF sec. 6)
- Q1 D-1 on the diagonal: `directional_parent_family.build` refuses any psi >= 45 deg row whose forward radius decreases
  ("reverse V-side flare", owner D-1). It blocks diagonal contraction (X sections) and caps native Track B pinch depth
  (~32 deg at n 4 / a0 8; n <= 3 always refused). Workaround in use: raise the base start angle (`--a0c 12-14`), which
  confounds depth. Keep D-1 at 45 deg, or restrict it to near-V (e.g. psi >= 67.5)?
- Q2 Area-coordinated constriction needs a downstream V term (KH-027); proposal: a NEW versioned v2 kernel variant (no
  edit to `_directional_sculpt_v2.py`, which every directional parent digest hashes).
- Also: V5g refusal cause on FAV-001 was "lobe enters the shoulder" (32/32), not the reversal rule doc 12 sec. 7 names;
  correction recorded in `docs/evidence/hf16k_section_diag_law_2026-12-01/README.md`.


## 2026-12-01 HF950 V3 construction research
Six wall-only screens complete; see docs/research/typologies/rcf_hf950_reconstruction_2026-12-01/V3_RESULTS.md. Contract gap: existing STEP dispatcher does not register HF950 vaned shell. Need integrator-owned versioned adapter, actual source cap, tags, closed rigid solid, symmetry and thin-vane convergence before BEM. Offline compiler uses existing native FREEFORM, no new registered family or shared solver edits. Do not treat vane CAD as solved.


## 2026-12-01 HF950 V5 mechanism results / STEP cap blocker
Four matched V5 wall screens complete; flare6 J10.184 / OEM six-width RMSE9.63deg; no loading resolution. See docs/research/typologies/rcf_hf950_reconstruction_2026-12-01/V5_RESULTS.md. Short-rib source cap probe refused by strict multicell driver-face selector; native cap is curved (z 0..0.314 mm), attempted planar closure area differs from bore. Integrator must preserve native source geometry through STEP label/repair, not loosen guard or pass arbitrary tags. Existing compare.hornfab_side.solve_reference supports a prebuilt mesh diagnostic once admitted. No new registry/schema/solver changes; no GPU interference.


## 2026-12-01 — system architecture WP0/WP2 first implementation slice
- Controlling plan: docs/handoffs/HORN_WOOFER_SYSTEM_ARCHITECTURE_IMPLEMENTATION_2026-12-01.md. Evidence: docs/evidence/system_architecture_wp2_2026-12-01/{README.md,screen_replay.json}.
- Scoped clean-file edits only: system/optimize.py, system/portfolio.py, tests/system/test_horn_import.py, tests/system/test_portfolio.py. Per-XO advisory radius evidence; corrected moving balloon peak; bounded interpolation; actual signed H/V total widths and existing H/V shape screen; both planes required; report identity policy xo_local_radius_and_hv_shape_v1. Historical reports untouched. 38 targeted tests passed in 1.58s, exit 0; no solves. Real replay 16/16 previous blanket FAIL -> exploratory SCREEN, zero accepted shape bands (2 samples vs minimum 3 per overlap band). Do not treat this as a speaker pass.
- WP0 physical-intent/build/request identity and exact manifest join remain open; shared dirty files avoided. Next: cabinet W/H/D search, exact stage identities, WP1 actual source model and WP3 metric corrections. Parent integrate INDEX/CODE_MAP/CONTINUITY/ISSUES/catalog in own scoped changes; no git staging/push or new solve authorization here. Existing agent ownership and active lanes preserved.

## 2026-12-01 evening - HF16K round 2/3 results and owner question Q3

- Batches landed: Track B screen 2 (3/6 jobs), Track C b1/b2/b3, Track D F1/F2, FAV-001 b2. All in
  `docs/evidence/hf16k_{trackb_screen,trackC,trackD,section_diag_law}_2026-12-01/`; table rows 21-30 in
  `docs/research/typologies/hf16k_throat_mechanisms_2026-12-01/07_HANDOFF_2026-12-01_PM.md`.
- **Lead is Track C c5_p65h25** (native pinch w/d 0.65 at z 55.5 + H flare-onset delay 25 mm): 4-16 kHz H corridor miss
  2.5 deg, 8-12.7 kHz miss 0.2 (Hmin 68.6), 12.7-16 miss 14.7 (Hmin 53.2), no band event. Co-lead c6_p60h25.
- **Q3 (owner decision, new):** the 4-10.7 kHz CD shape is solved and source-robust; everything at 11.3-16 kHz moves
  13-28 deg with the Psi01 source model, and the matched-cap test showed that entry-angle "gains" there can be pure
  source artefact (KH-028). Options: (a) promote on 4-10.7 kHz with the top band as a bracket range; (b) build an explicit
  throat wavefront model before further geometry nights; (c) keep spending nights on waist variants. Recommendation: (a)
  now, (b) before any 11.3-16 kHz promotion, not (c).
- **D-1/Q2 now cap three of the four strong knobs** (evidence, not opinion): w/d 0.55 + H delay >= 15 mm is refused by D-1
  (`reverse V-side flare`); w/d 0.65 + delay 30/35 mm and 0.60 + 35 mm fail grid self-approach (`min non-adjacent gap
  4.1-6.9 mm < 2t + 2 mm`). Only w/d 0.60-0.65 with delay 25 builds. This strengthens the case for the separately
  versioned kernel term in Q2 rather than more config retries.
- Track B depth is exhausted (w/d 0.45 raises waist aspect to 3.31 and costs the top band); its position arms died at
  mesh build with `non-sliver triangle(s) ... in the y=0 symmetry plane` (3/6 of screen 2). Track D is closed.
  FAV-001/V5gd X sections are buildable but not acoustically free; no Sobol on that family without an owner go-ahead.
- Pre-existing, unrelated to this work: `tests/test_bo_physical_composite.py::test_physical_fit_is_research_only_and_tagged`
  fails with `result.status == 'unavailable'` in this environment; the 155 research/knowledge tests pass.


## 2026-12-01 - owner-directed 10-inch home monitor catalog expansion

11 new system driver T/S + partial geometry pairs under examples/systems/{driver_ts,driver_geometry}; 15 total GUI driver records, 13 near-10-inch. Narrow clean-file GUI discovery patch in hornlab_search/gui/data_hw_new.py, no changes to dirty woofer_seed.py or historical default cohort. 73 focused tests pass; no GPU/mesh/solve, no git mutations. Actual seed screen two horns/13 drivers accepted all catalog records, no shortlist due sparse XO grid and small 2-box sample/gates. See docs/evidence/teninch_driver_catalog_2026-12-01/README.md for source links, caveats, exact output and next actions. Integrator: add INDEX/CODE_MAP/evidence catalog pointers and continuity/issues at integration; existing shared docs dirty, preserved. Live GUI GET timeout; use normal restart when safe. Missing installed geometry stays unresolved; PURIFI/Satori power mapping explicit not AES; no inferred polar/phase. All new work local/uncommitted.

## 2026-12-01 late - HF16K senior cycle: WP0 + WP1 results, WP2 next

- Senior decisions applied: D-1 -> build a new experimental family with three diagonal policies (45 deg / 67.5 V-protect
  / physical-only); Q2 -> versioned downstream V term with free/partial/full area compensation; Q3 -> p65 and p60 are
  provisional research finalists (H through 10.7 kHz established under ideal-source conditions; V/spectral and >=11.6 kHz
  source dependence open). Checkpoint: `docs/research/typologies/hf16k_throat_mechanisms_2026-12-01/08_SENIOR_CYCLE_CHECKPOINT_2026-12-01.md`.
- **WP0 correction (blocking for earlier claims):** c2's "alpha bracket" was an independent builder rebuild (10580 vs
  10586 nodes), so it was never a valid node-wise superposition; 07 handoff row 25 is corrected. Rule: bracket by copying
  the solved config and changing only `solve.source_profile_alpha`. Alpha +1 is a ~3.5x stress (a01 ~ 0.70), not the
  a01 = 0.2 standard bracket. m = 0.432403 re-fitted on the Track C mesh (linearity 0.00045 dB); m belongs to the 36 mm
  source disc, not the horn.
- **WP0 measured:** with the standard bracket, p65 4-8 kHz H 68.4-85.1 and 8-10.7 kHz H 78.3-86.1 are unchanged;
  12.7-16 kHz spans 44.1-63.9 (+/-10 deg). The old "12.7-16 collapses to 35.8" was the stress case.
- **WP1 measured (bracket drivers, ratios only):** the pinch raises normalised throat resistance 0.86 -> 1.55 at 1-2 kHz
  (+2.4 dB output, 1.1 dB less drive) - a benefit - and lowers it 1.07 -> 0.90 at 2-4 kHz (-0.9 dB), detrended ripple
  0.04 -> 0.21, phase -16 deg. 8-12.7 kHz Re(Z) is unchanged but output drops 2.6 dB, so that band is NOT a loading
  effect. Absolute SPL/efficiency uncalibrated (assumed Sd); one measured driver impedance would retire the bracket.
- **WP2 is the next task** (spec in 08 sec. 6): new versioned kernel + registered family, neutral parity, independent
  waist depth / position / passage / downstream V expansion / diagonal policy, bracketed inverse maps. WP3 pre-registered
  as 5-8 new solves (position pair, area-compensation pair, three D-1 policies, optional V expansion) with reused controls.
- Tooling: `hf16k_compare.py` metric_version 2 (band completeness/censoring, interior-only axdip with a window ladder,
  raw vs detrended Re(Z), null semantics, grid-intersection deltas); 8 tests pass.
- GPU: `hf16k_wp0_b1` (2 solves) and `hf16k_wp1_c2dense` (1) done clean; the HF950 CMA lane held the lock 19:28-19:55 and
  was waited for. No lock held now.

## 2026-12-01 - Lane A (source/physical model): calibration scenarios, installed-asset identity, scenario sensitivity

## 2026-12-01 - Lane B (metrics/DSP/study): crossover study v2, raw-primary metrics, superseding revision

Scope: `hornlab_search/system/crossover_study.py`, `tests/system/test_crossover_study.py` (unchanged
assertions), NEW `tests/system/test_crossover_metrics.py`, NEW
`docs/evidence/horn_woofer_correction_2026-12-01/API_lane_b.md`. No git mutation, no GPU/mesher/solve,
no production scoring or frozen-contract change. Historic reports in
`system_runs/system/crossover_study_2026-11-30/` are byte-identical; v2 is written beside them as
`crossover_study_v2_<candidate>.json/.md` with `metrics_schema: crossover_metrics_v2` and a
`SUPERSEDES` header. Acceptance reproduced offline: P1 raw 21.763746 / masked 0.376672 dB, P3 raw
14.261579 / masked 0.419827 dB, dedea434 refused (`XO_WINDOW_TOO_SPARSE` + `XO_WINDOW_NO_SAMPLE_NEAR_FC`,
4 samples in window, common-band raw 6.449 dB), all three `admissible_rows: []`, `winner: null`.
Branch LP slopes -22.747 (P1) / -22.944 (P3) dB/oct beside sum tilts +2.398 / +4.348 dB/oct: the v1
"acoustic HP/LP" was the summed tilt.

**Cross-lane request (parent owns `hornlab_search/system/score.py`; do not edit from this lane).**
`score.flag_off_axis_cancellation` still carries the audited sign/selection defect (P0-7). Exact hunk,
`score.py` after the `dips` loop:

```python
    dips: dict[str, float] = {}
    for key in keys:
        values = arrays[key][mask]
        finite = values[np.isfinite(values)]
        if finite.size == 0:
            continue
        dips[key] = float(on_level - np.min(finite))

    worst_key = max(dips, key=lambda k: dips[k]) if dips else None
```

Proposed replacement (only if another caller needs it; Lane B no longer calls this function):

```python
    if int(np.count_nonzero(mask)) < 5:
        return {"status": "SCREEN_ONLY", "axis": "crossover_physics",
                "detail": "fewer than 5 stored samples in the crossover band; a sparse window "
                          "can neither show nor exclude a narrow null",
                "band_hz": band_hz, "worst_drop_db": 0.0, "worst_direction": None,
                "on_axis_ripple_db": None, "dips": {}, "sparse": True,
                "token": "NULL_DETECTOR_SPARSE_IN_WINDOW", "proves_absence": False}
    dips: dict[str, float] = {}
    for key in keys:
        values = arrays[key][mask]
        finite = values[np.isfinite(values)]
        if finite.size == 0:
            continue
        # positive dB = dip below THAT direction's own crossover-band mean
        dips[key] = float(max(0.0, float(np.mean(finite)) - float(np.min(finite))))

    worst_key = max(dips, key=lambda k: dips[k]) if dips else None
```

Rationale: with its own band-mean-normalised off-axis curves and a negative `on_level`,
`on_level - min` produced negative dips, so `max()` selected the SHALLOWEST direction. The recorded
`crossover_study_case-dedea434.json` states `worst_direction: "v-30", worst_drop_db: -2.946` while
`dips["v+30"] = -4.793` is deeper. `MAX_CANCEL_DEFICIT_DB`-style caps are not involved. Lane B's
in-lane `_null_detector` fixes both the sign and the selection and states the convention on every
result, so the v2 reports are correct without this change; the request is only so other callers of
the production helper do not inherit the defect.

GUI note (parent/GUI owner): the existing glob `system/crossover_study_*/crossover_study_*.json`
already matches `crossover_study_v2_*.json`, so v1 and v2 reports will both be listed; the reader must
key on `metrics_schema` (`crossover_metrics_v2` present/absent) and must not render
`acoustic_slopes` as acoustic HP/LP or `directivity_step_db` as directivity. Field-by-field contract:
`docs/evidence/horn_woofer_correction_2026-12-01/API_lane_b.md`.

Implemented (only in `hornlab_search/system/calibration.py` + `tests/system/test_calibration_scenarios.py`, both mine):
additive `CalibrationRecord.scenario` (omitted from `to_dict()` when None, so every legacy record keeps its
exact payload and `calibration_id`  -  the 2026-11-30 replay still hashes `bb27f1ffcc8193c9`), `SCENARIO_SPECS`
(RAW / GEOMETRY_NORMALIZED / SYNTHETIC_DRIVER_SCENARIO / REAL_DRIVER_INFORMED / MEASURED_VALIDATED /
UNSPECIFIED), `scenario_spec`, `scenario_of`, `spl_policy_for`, `require_scenario_sum`, `check_scenario`,
`unit_normalized_record`, `installed_asset_identity`, `require_installed_asset_matches`,
`ScenarioEnvelope`, `scenario_sensitivity`. `apply_calibration` refusal behaviour is unchanged; it only adds
`scenario` / `scenario_label` / `scenario_spl_policy` / `absolute_spl_allowed` to
`physics_provenance["calibration"]`. 9 new hermetic tests; 37 pre-existing Lane A tests unchanged and passing.

**Requested hunk (NOT applied: file is evidence-owned).** `docs/evidence/horn_woofer_system_2026-11-30/replay_calibration.py`
hardcodes `HORN = runs/20261118T200653Z-screen-31495a/designs/9e02db06ecc3/response.npz` and synthetic
Re=6 / Sd=44 cm2 / Mmd=2.5 g / Fs=500 Hz / Qms=4 / BL=16 Tm. Its demo record is a SYNTHETIC scenario, not a
production default. Exact requested change in `_prepare`, after `record = CAL.driver_informed_record(...)`:
```
    record = CAL.driver_informed_record(..., scenario="SYNTHETIC_DRIVER_SCENARIO")
    CAL.require_installed_asset_matches(
        impedance_source={"design_hash": HORN.parent.name,
                          "path": HORN_REL.as_posix(),
                          "throat_area_m2": throat_area_m2(horn)},
        response=response,
        expected_identities={"source_geometry_hash": result.provenance.source_geometry_hash})
```
Consequence to decide deliberately: with today's artifacts that call REFUSES
(`CALIBRATION_INSTALLED_ASSET_UNVERIFIED`, because the horn design dir and the installed case share no
comparable identity key)  -  which is the correct outcome for a fixed path, but it turns the historical replay
into a refusal. The parent/evidence owner must either (a) keep the replay as a labelled historical synthetic
demo and print `assumptions["installed_asset_check"] = NOT_PERFORMED` (what
`driver_informed_record(scenario=...)` already records when no identity is passed), or (b) add the real
identity linkage first and then apply the hunk. Do not silently keep the fixed path as a production default.

**Contract gap recorded (parent decision, no edit made):** nothing in a Boundary Lab case links the installed
assembly to the horn whose standalone `z_throat` produced the driver transfer. `run/manifest.json` and
`run/request.json` carry mesh paths/sq256 and `compiled-system.json` carries the horn source group
(`boundary:horn:sd1d1001`), but no horn design hash, asset id or `StagePlanV1`-style linkage, and
`contracts.SourceBasis` has no horn-identity field. So `require_installed_asset_matches` can only compare
declared keys the caller supplies; a production call must pass the linkage from `StagePlanV1`
(`horn_design_hash` / `horn_mesh_sha256` / `source_group` + `pose_geometry_id`). If a durable field is wanted,
the minimal additive change is an optional `physics_provenance["installed_asset"]` mapping stamped by the BL
reader/builder  -  `installed_asset_identity` already reads that key first. Owner: parent (contracts.py /
bl_results.py); Lane A does not edit it.

## 2026-12-01 - research-basis completion tranche: lane ownership and ID reservation (parent integrator)

- Parent owns integration only; no git mutation authorized. Baseline verified live: HEAD cebf605b, branch hornfab-all-2026-11-18, 338 dirty paths at 2026-12-01 inspection; strict `literature doctor` exit 0, 25/25 bridge edges, counts 81 sources / 31 claims / 35 concepts / 15 metrics / 18 routes; live bench arm C 11/19 hit, 13/27 recall, 13/95 precision (moved from handoff's 12/19 / 14/27 after HF16k additions).
- RESERVED claim IDs KH-032..KH-045 for this tranche. Do not reuse. Existing KH-017..KH-031, docs/knowledge/sources.yaml and docs/knowledge/vocabulary.yaml are HF16k-lane-owned: research-basis lanes must READ them only and coordinate corrections here, never overwrite.
- Owned scopes this tranche: (a) bridge lane -> literature.py, EVIDENCE_BRIDGE.yaml, docs/knowledge/derived/DERIVED_CORRECTIONS.yaml, tests/test_research_literature.py; (b) independent evaluator -> tests/agent_bench/research_blind_v1.* only; (c) coverage lane -> docs/knowledge/metrics.yaml, research_routes.yaml, new claim files KH-032+. No shared files.
- Known science issue for HF16k lane to reconcile: KH-018 prose says J0(kappa r) is zero on axis; J0(0)=1. First radial hard-wall zero is r/R≈0.6276 (2.4048/3.8317). Split math proposition from model choice and empirical outcome; do not assume the RHS code is wrong.
- Skill wrapper gap: .agents/skills lacks hornlab-evidence, hornlab-gpu-job, hornlab-render, hornlab-directional-sculpt; descriptions belong to other lanes. Parent requests owners add wrappers; research-basis lane does not create them.

- 2026-12-01 Lane A pointer (append-only): this lane's heading is `Lane A (source/physical model)`; a concurrent Lane B block landed between that heading and this lane's body, which begins at `Implemented (only in hornlab_search/system/calibration.py`. Both blocks are intact; nothing was moved or rewritten.


## 2026-12-02 - Horn Explorer read-only preflight (append-only, no implementation)

[- Scope: CPU-only read audit at HEAD cebf605; no tracked source edited, no solver/job/git mutation in the preflight pass. Packet in gitignored scratch/2026-12-01_horn_explorer_preflight/; committed summary docs/evidence/horn_explorer_preflight_2026-12-02/README.md, plus CONTINUITY/ISSUES/INDEX/CODE_MAP lines in this commit.]
[- Owner decision needed: the DeepSeek prompt names HornFab_Horn_Explorer_Opus_Handoff_Cost_Aware_v3.md, which does not exist; the 2026-12-01 Senior Opus Horn Explorer handoff was used instead. Confirm the attachment.]
[- Senior ruling needed before indexing: 94 run dirs contain the same design hash in both designs/ and verify/designs/ (349 occurrences); 10 V11 ledger hashes span both tiers with different physical_id and J (0636d3f22d5c screen J 3.7525 E2 vs verify J 3.6645 E1); sampled response NPZ digests differ. The handoff zero-collision statement is contradicted. Require explicit tier/artifact locators and ambiguity refusal; never dedup by design hash or catalog score_hash alone.]
[- Existing code to reuse, do not rewrite: tools/analysis/catalog.py scan_root/records_for; objective/replay.py replay_record/replay_run_dir (designs/ first, verify/designs/ second, L998-1000); dataset/identity_v2.py + catalog_identity.py (score_hash is schema identity, not replay score_id); gui/study_designs.py observations pagination; bo/pareto.py nondominated; search/cma_me.py descriptors. No Explorer route exists. DatasetStore is recovery-writing (r+b) and must not be a reader.]
[- Verified safe test output: tests/test_bo_pareto.py + tests/test_v11_evidence_ledger.py, 21 passed, exit 0. Other candidate tests unreviewed for side effects; none run. No full-suite claim.]
## 2026-12-01 - science verification of KH-017..031 -> HF16k lane (exact coordinated corrections, parent did NOT edit claims)

Independent read-only verification reproduced the numerical tables but found prose/scope defects. Owned files left untouched; please apply in your lane.

- P0 KH-018 math (file line 94): "J0(kappa01 r), zero at axis, reversed sign at outer ring" is false. J0(0)=1 (maximum at axis); the (0,1) node is r/R=2.4048/3.8317=0.6276 and J0(3.8317)=-0.4028 at the wall. More importantly the SHIPPED WP16 RHS is not that eigenfunction: it uses J0_FIRST_ZERO=2.4048255576957728 (Dirichlet zero), so it is ~0 at the wall with no sign reversal (docs/archive/2026-10/CONE_SOURCE_MODEL_PLAN_2026-10-29.md:80; docs/evidence/hf16k_src_2026-12-01/analyze_wp2a.py:3-7). It projects 0.6967 onto the true (0,1) and carries 94.7% of zero-mean energy (independently reproduced). Correct prose: name the surrogate explicitly; do not call it a (0,1) mode. Table cut-ons 11.62/5.58/9.26/12.74 kHz and norms 0.162/0.119/0.068/0.046 reproduce exactly; the dB are POWER (10log10), pressure would be -19.1 dB - state this so it is never compared to SPL dB.
- Scope: KH-018:3,9,79-86 "only plane + radial modes matter" conflicts with your own 01_RESEARCH_RECONCILIATION.md:42-43 (6188 says (0,1) AND (1,0) matter) and :49-50 (measured m>=1 asymmetry). KH-017:65 says azimuthal modes matter - resolve the tension. KH-018:104 "reliable to design 10-11.6 kHz" is piston-model-only. Nothing supports "angular modes irrelevant" in directional/asymmetric geometry.
- KH-024: "monotonically falls" breaks at w/d 0.45 (screen-2: miss 8.4, Hmin 45.3). Make provisional; add trend holds down to ~0.55, reverses at 0.45. KH-024:19 and KH-025:10 mislabel alpha=+1 as "the Psi01 bracket": it is a ~3.5x stress (a01 ~ 0.70); standard bracket is a01=0.2 x 4 phases. KH-026:16 is correct.
- KH-029:8-9 merges two arms: split "miss 7.5/5.7/4.7 (z 14-180)" from "spread 8.7 / 1.0 dB (vm12near, z 14-90); near-throat miss 6.6".
- KH-030:11 "69.67 % Psi01" is a projection coefficient (0.6967, 94.7% of zero-mean energy), not a percentage of Psi01; :24 radius-free re-fit rule should be dropped. KH-031:17 band_hz [300,8000] excludes the 8-12.7 kHz sentence at :11 -> [300,12700] or move the sentence. KH-031 mixes dense (300-8000, rear 4, 2650 dof) and fine (4-16k, 10632 dof) runs: declare both identities. KH-028:11 "no better than (13.9)" is wrong - 10.1 is better. KH-019:77 "No measured HF-beamwidth data" contradicts :81-85 -> "no measured HF-beamwidth advantage". KH-022: "matches 0.378 within tolerance" is 0.359 vs 0.378 (5 %).
- The five "dropped" refs are ALREADY in sources.yaml (MAKARSKI-61507 :177, AES-12743 :199, AES-12845 :218, BATIK-ROSSE :779, DIYAUDIO-ATH4-BLD :818) with dossier anchors in 01 and 06; nothing to restore. Two real source defects: sources.yaml:834 anchor #diyaudio-p545 does not exist (use #bld-params) and :180 year 2009 vs :191 year 2006.
- PDFs verified: 3 files, SHA256 prefixes b1773f1f (6097, 9 pp), 38900886 (6188, 18 pp), eaf4f85f (thesis, 170 pp); page counts agree with sources.yaml.
- Open scientific question for the solver lane, not a claims edit: should WP16 be re-run at 3.8317 instead of the 2.4048 Dirichlet surrogate? The surrogate under-weights the wall-negative lobe.

## 2026-12-02 - SOURCE-EDIT FREEZE / integration publication pass (parent integrator)

- Parent integration pass started 2026-12-02. Requested source-edit freeze across all lanes for the duration of this pass; no new feature/research edits. Do not kill processes, remove `runs/.gpu.lock` or `runs/.cpu.lane.lock`, or modify active run directories. Active GUI/visualization http servers and a stale GPU lock (holder pid gone) were observed and left untouched; no GPU solve launched.
- Re-established state: HEAD `372cb59d`, branch `hornfab-all-2026-11-18`, upstream in sync (0/0). Dirty tree grew 347 -> 349 paths during inspection (concurrent lanes), consistent with the 2026-12-02 preflight (98 mod / 238 untracked). Recoverable snapshot taken BEFORE any edit: `C:/Users/hunte/AppData/Local/Temp/opencode/hornfab-integration-backup-20261201-204129` (349 files, 34.15 MB, GIT_STATE.txt + binary-inclusive patches + MANIFEST.tsv hashes).
- Three review lanes dispatched with disjoint ownership (A geometry/optimization/configs; B system/GUI; C research/evidence/hygiene). Subagents may not stage/commit/push or touch shared pointer docs; parent owns all git mutations and CONTINUITY/ISSUES/ACTIVE_STATE/INDEX/CODE_MAP/START_HERE/CATALOG/AGENTS/CLAUDE/README/.opencode.
- Do not edit another lane's files during this pass; append conflicts here instead.

## 2026-12-01 - reproducible bug found during fresh-tree validation -> bridge lane

- Fresh HEAD (372cb59d) extract built a worktree-mode index and a pinned query in `--json` mode CRASHED: `TypeError: '<' not supported between instances of 'bool' and 'str'` in `json.dumps(..., sort_keys=True)` at literature.py dispatch (~4393 after your edits).
- Root cause isolated, not speculative: `docs/knowledge/claims/KH-004_*.md:36` and `KH-016_*.md:80` contain `review: {by: parent, on: 2026-12-01, level: not_independently_checked}`. PyYAML 1.1 parses the bare key `on` as boolean `True`, so the emitted `review` dict has keys `'by'`, `True`, `'level'`. Reproduced by direct `L.query(...)` walk: `/recommended[3]/review keys= [('str',"'by'"),('bool','True'),('str',"'level'")]` with value `datetime.date(2026,12,1)`.
- It is data-dependent: the canonical worktree `--json` query happened not to include those claims in the top-5, so it passed; the fresh-tree index did. Do not dismiss it as environment-specific.
- Need a normaliser that converts YAML scalar keys to strings (and dates to ISO strings) on the packet before JSON rendering, plus a regression test with an `on:` claim in the ranked set. Do not change the claim front matter (owned by the research layer/HF16k lane) as the only fix.
- Fresh-tree validation otherwise: `git archive -o <tar> HEAD` then `tar -xf` worked (7081 files); direct `git archive | tar -x` through PowerShell native pipe corrupts the tar - use the -o form.

## 2026-12-01 - Horn Explorer: V11 ledger drops same-run verify observations (owner of tools/analysis/v11_evidence_ledger.py)

`process_run` lists `verify/designs/<h>` rows but replays them with `replay_run_dir(run, h)`, which reads
`designs/<h>` first. When both exist in one run the verify row gets the SCREEN replay (same physical_id) and
`dedupe` folds it into `also_in`. Current ledger: 27 rows have such a sibling (15 replayed); those verify
observations are missing. Exact change proposed (not applied): for `tier == "verify"` call
`replay_run_dir(run / "verify", h, brief=brief, config_path=run / "config.yaml")`, then re-run the ledger and
`python -m hornlab_search.explorer build`. The Explorer already records them as separate observations with
`exclusion = tier_collision_not_replayed`. Evidence: docs/plan/HORN_EXPLORER_ADR_2026-12-01.md section 3.

## 2026-12-02 - integration pass: four blocked items from research/hygiene lane (parent action)

Parent review of the dirty tree found and handled four items that must NOT be published as development work. Details preserved here and in the pre-edit backup; the parent, not the lane, owns the remedy.

1. **Unauthorized campaign approval (REVERTED to HEAD).** Five `docs/queue/v11_bo_day_2026-11-23/*_APPROVAL.json` (home_morph, home_petal, home_twinray, photo_twinray_xo900, v11_fold_metric_adaptive20) were flipped `HELD_PENDING_PARENT_RELEASE` -> `APPROVED_FOR_CANARY` with `authorized: true` and re-pinned `task.study_id` (df786102...->53dc6fb8..., d10ae374...->13a09479..., 014360aa...->989669aa..., 3a0a4264...->ffd1a50a..., a5d78f8d...->d9833e26...), citing chat "run bayesian on them" at 2026-12-01 00:13 EST. The sixth sibling (v11_fold_metric_adaptive) stayed HELD, so the set was internally inconsistent. No verifiable owner release or study-identity re-pin authorization exists in the repo. All five were restored with `git checkout HEAD --`; their original bytes remain in the pre-edit backup. OPEN for owner: is that release genuine, and may a frozen study_id be re-pinned at all? Do not re-stage until answered.
2. **Tool-rewritten OpenCode config (REVERTED to HEAD).** `.opencode/oh-my-opencode-slim.json` had lost `fallback.initialRetryDelayMs: 1000`, `backgroundJobs.concurrency.defaultConcurrency: 6` and the `gh_grep` MCP grant while formatting stayed unchanged: a tool rewrite, not an intent. Restored; the file is force-tracked for reproducibility.
3. **ATH reference rewrite (HELD, not committed).** `docs/research/typologies/ath_reference_benchmark_2026-11-30/13_GEOMETRY_INTELLIGENCE_AND_NATIVE_TRANSFER.md` (121 changed lines) is mostly ASCII folding but inserts measured values (3.83 / 2.53 / 1.2-2.4 / 0.45-3.8 mm), deletes prior 0.2 and 6.5 table entries, softens "solid; outer shell present" to "frame documented, not certified", and changes `§6D` to `5D` (now dangling). Needs line-by-line owner sign-off; an encoding-only commit would be false. Left dirty and unstaged.
4. **Regenerated evidence PNGs (HELD, not committed).** Eight tracked `docs/evidence/hw_gui_correction_2026-12-01/walk/*.png` were regenerated in place (case_hub_1122, case_hub_case1, compare differ by up to 202/223 per channel; compare_studies_ok changed dimensions). Restored to HEAD; the new untracked `compare_v2*.png` may be committed separately as a dated supersede with a provenance note.


## 2026-12-01 - Lane C geometry/evidence audit: 5 suggested changes, none applied (read-only lane)

Lane C of `docs/handoffs/HORN_WOOFER_SCIENTIFIC_CORRECTION_2026-12-01.md` section 3. Deliverable:
`docs/evidence/horn_woofer_correction_2026-12-01/LANE_C_GEOMETRY_AUDIT.md`. No file edited; the items
below are in other lanes' files, so per AGENTS rule 5 they are recorded here instead.

1. **Packet fidelity label describes the screen, not the solve** (`hornlab_search/system/stage_plan.py`,
   `StagePlanV1.driver`). All three R1/R1b cases were staged by `reference prepare` and carry Boundary
   Lab's hard-coded demo motor - `case.blab.json` ->
   `physical_system.components["vented/driver"].parameters` = `{bl_n_per_a 8.0, cms_m_per_n 4e-4,
   le_h 5e-4, mmd_kg 0.035, re_ohm 5.8, rms_n_s_per_m 1.5}` in `dedea434`, `64112` and `6db07e17` -
   i.e. identical for 12PR300-proxy and 10PR320, differing only in moving area (0.05285380 vs
   0.03427001 m2) and `driver_y`. The packet's `driver.model_fidelity` (`T_S_SCREEN`,
   `T_S_SCREEN_AREA_EQUIVALENT_PROXY`) is a property of `driver.lf_screen`, which never reaches the
   BEM/FEM. Suggested hunk: add `driver.staged_motor` (the eight BL component parameters, or
   `None`) and refuse/annotate a packet whose `staged_motor` is BL's `DRIVER_DEFAULTS` while
   `model_fidelity` names T/S; `motor_map.py` + the `bl_motor12pr` staging already show the real-T/S
   form (`{14.1, 2.3e-4, 4.2e-4, 0.0295, 5.4, 1.4}`). Without it, `fidelity` can be carried across the
   packet->case join and read as a solved-system claim.

2. **`pose.clearance_mm` is the required floor, not the achieved gap** (`system/assembly_pose.py`
   `to_dict`, consumed by the packets). All three packets carry `pose.clearance_mm = 3.0` while the
   achieved value is `min_clearance_mm` = `10.440306440626852` / `37.12142236733655` /
   `10.741376473711139`, and `pose.clearance.min_distance_m` holds the same quantity a second time.
   Suggested hunk: rename the geometry-payload key to `clearance_required_mm` (or carry both
   explicitly). A consumer that reads `clearance_mm` reports a 3.000 mm assembly.

3. **`on_axis_null` guard is a 60 dB depth threshold, so a 7.7 dB on-axis notch passes**
   (`hornlab_search/system/crossover_study.py`, `metrics.directivity.on_axis_null.threshold_db =
   60.0`). `dedea434` on-axis at 1000 Hz is 13.55 dB below its band maximum, so every `D(theta,1000
   Hz)` in its v2 report is normalised to a notched reference and reads `+0.85 dB` (h+/-30) and
   `+5.04 dB` (v+30) - an "off-axis gain". Suggested hunk: add a local-notch guard (exclude a
   frequency whose on-axis is more than ~6 dB below its +/-1/3-octave neighbourhood) alongside the
   global depth threshold. Lane B owns the file; not edited here.

4. **README repeatability sentence is internally inconsistent**
   (`docs/evidence/horn_woofer_system_2026-11-30/README.md`, R1b "Repeatability finding"):
   "<= 3.6e-3 relative, <= 0.010 dB, <= 0.20 deg phase" - 3.6e-3 relative is ~0.031 dB, not
   <=0.010 dB. Independent recomputation from the raw probe fields of `64112` vs `6db07e17` at their
   three shared frequencies, all five probes, both excitations: max **0.036 dB** and **0.53 deg**.
   Historical evidence - do not edit; use the corrected bound in the next revision.

5. **The 5-probe set is not symmetric about any acoustic axis** (`crossover_study` `validity.
   angular_validity` declares `vertical: [-35, 35]` with `v+/-30` as the sampled directions). The probes
   are 0/+/-30 deg about the cabinet centreline at `(0,0,0)`, which is 9.33 deg below the horn axis and
   6.09 deg (`dedea434`) / 7.23 deg (`64112`) below the horn-woofer midpoint; the vertical pair is
   asymmetric by 18.7 deg horn-relative and 12.2/14.5 deg about the midpoint. Suggested future-work
   note (no code change now): a study should declare an explicit design axis and emit probes about
   it, and should not read a `v+30` vs `v-30` difference as a symmetric directivity sample.

Informational, no change requested: the saved `acoustic:interface-radiated-pressure` decomposition
(`q0003`, sources `vented/port_interface` / `radiation:other-exterior` / `radiation:total`) shows the
port mouth at the same level as the rest of the cabinet at 1400 Hz in both builds (-2.34 vs
-2.96 dB in `dedea434`; -12.47 vs -12.46 dB in both 10PR320 builds), so no 1400 Hz explanation may
omit the port.


## 2026-12-01 - research-basis completion tranche: final measured outcome (parent integrator)

- Implemented, no git mutation by parent: typed evidence bridge (6 v2 production edges pinning exact cells/hash/identity for KH-016; 25 legacy edges preserved), DERIVED_CORRECTIONS.yaml, query readiness + --require-ready (exit 4), mandatory bridge rendering; _packet_jsonable regression fix for YAML `on:` bool-key JSON crash; KH-032..040, metrics.yaml 15->34, route coverage; legal primary-source acquisition manifest; independent hash-pinned blind set + harness gate.
- Exact validation: doctor 31/31 edges (6 typed OK, 0 errors/warnings), doctor --strict warnings=[], 9 research modules 208 passed exit 0, link check 131 links broken=0, fresh HEAD archive build and pinned query OK, default 30-case regression exit 0 arm C 11/19 hit 13/27 recall. opencode skills discoverable and 12/12 wrappers present.
- BLIND RESULT IS NEGATIVE, report honestly: single run of 38 independently authored unseen cases (yaml eda31762..., qrels 4e28ea12...) exited 1. Arm C hit@5 6/32 (0.188), recall@5 7/51 (0.137; Wilson95 0.068-0.257), vs rg 23/32, 27/51 and BM25 19/32, 26/51. Required-source recall 13/16 = 0.8125 (Wilson 0.570-0.934), below predeclared 0.90 floor; applicability not mechanically scored (27 human cases). All 51 required paths exist inside the declared corpus, so this is a real routing/ranking failure, not bad keys. Misrouting reproduced on unseen phrasings; crossover query routes correctly. Pilot guard marks set used: NO tuning, no blind re-run claim.
- Status: structurally complete, scientifically NOT certified. Advisory use defensible; do not promote to a release gate. Next legitimate step is a routing/Ranking fix followed by a NEW independently authored blind set, never a re-run of v1. Full record: docs/handoffs/research_basis_2026-12-01/06_IMPLEMENTATION_AND_VALIDATION_2026-12-01.md.
- Concurrent lanes committed during the tranche (372cb59d, 82fd3249, f0d039c2, 9f564a7e, 4adc0af1, then more). Parent made no git mutation. Frozen candidate hashes in candidate_freeze_2026-12-01.json remained unchanged at last check.

## 2026-12-01 - independent review disposition (research-basis tranche close)

- Independent reviewer verified all 9 frozen hashes, re-derived the 6 typed cells, confirmed read-only M1 join, packet non-truncation, claim/metric code anchors and blind-key independence. Verdict SHIP-WITH-LIMITATIONS; refused to certify any retrieval-capability claim from the failed blind run.
- Fixed its three mechanical defects: (1) typed checker now rejects pointer array index != measure frequency_index (new bridge_frequency_index_mismatch + regression test); (2) KH-037 locator corrected to literature.py:3973-3974 / 4014-4027; (3) KH-040 PROPOSAL_POLICIES corrected to six items (:55-56); also KH-039 typo.
- Post-fix: 9 research modules 210 passed exit 0 (46 literature), doctor 31/31 edges 6 typed OK 0 errors/warnings, doctor --strict clean, 131 links broken=0. Blind set NOT re-run (pilot burned); no tuning.
- Conclusion unchanged: structurally complete, scientifically NOT certified for grounded decisions; advisory use only. Report 06 section 4 has the full disposition.


## 2026-12-02 — Horn Explorer v2 (Opus): integrator manifest and cross-lane findings

CPU-only, no git mutation, no solver/GPU/job. Decisions: `docs/plan/HORN_EXPLORER_ADR_2026-12-01.md`
section 10. Evidence: `docs/evidence/horn_explorer_wp2_2026-12-02/README.md`.

**1. Commit manifest for the parent integrator (Explorer-owned; commit together).** Without the
package, a checkout that already has the committed route/JS breaks `/api/explorer/*` (lazy import).

```text
hornlab_search/explorer/__init__.py      (untracked)
hornlab_search/explorer/__main__.py      (untracked)
hornlab_search/explorer/archive.py       (untracked, new)
hornlab_search/explorer/build.py         (untracked)
hornlab_search/explorer/query.py         (untracked)
hornlab_search/explorer/size_backfill.py (untracked)
tests/test_explorer.py                   (untracked)
tests/test_explorer_size_backfill.py     (untracked)
hornlab_search/gui/static/explorer.js    (modified; Explorer-owned)
hornlab_search/gui/server.py             (modified: +4 lines inside the `head == "explorer"` block only)
docs/plan/HORN_EXPLORER_ADR_2026-12-01.md (modified; Explorer-owned)
docs/evidence/horn_explorer_wp2_2026-12-02/ (new: README, bench.json, coverage.json, 3 screenshots)
```

Not Explorer's and not touched: the `hornlab_search/gui/data.py` diff in the tree (sandbox preview
lane). Tests: `tests/test_explorer.py tests/test_explorer_size_backfill.py tests/test_bo_pareto.py
tests/test_v11_evidence_ledger.py tests/test_gui_elites_catalog.py tests/test_gui_views_elites.py`
junit 108/0/0/0; `tests/test_gui.py tests/test_gui_empty_checkout.py tests/test_gui_discovery.py`
junit 54/0/0/0.

**2. Proposed shared-doc lines (owners of these files, please apply in the commit).**

- `docs/CONTINUITY.md` (new top entry): "2026-12-02 Horn Explorer v2: full run archive (65,405
  occurrences / 1,486 tiers incl. all 1,156 measured Bayesian-study observations; 1,167/1,167
  successful study attempts linked), ledger as score overlay, corridor-v2 band evidence,
  augmented-Chebyshev preference ranking, GUI presets/compare/manifest/proposals. CPU-only, no
  solves. ADR section 10; evidence docs/evidence/horn_explorer_wp2_2026-12-02."
- `docs/ISSUES.md`: open "Explorer: derive main-lobe width / full-sphere DI / loading from
  response.npz into the feature cache" and "Explorer: ingest dataset-only records (no run
  artifact)" (owner: Explorer; plan ref ADR 10.7); close/annotate the WP1.5 corridor
  sampled-vs-weighted decision as resolved by corridor-v2.
- `docs/INDEX.md`: evidence line for `docs/evidence/horn_explorer_wp2_2026-12-02/README.md`.
- `docs/CODE_MAP.md`: `hornlab_search/explorer/archive.py` — optimizer-independent read-only run
  archive adapter (design occurrences, `mode=ro` study registries, proposals).

**3. Findings for other owners (no change made to their files).**

- Dataset/identity owner: `physical_solve_id` (design, mesh, solve hash) does not encode the solver
  library. 52 of 300 sampled same-id groups have different stored curves, all with different
  `hornlab_beat_bem` + `hornlab_search` SHAs (e.g. `runs/20261013T121958Z-screen-9e5a5c/designs/0b82d140c297`
  vs `runs/20261025T075549Z-screen-930b14/designs/0b82d140c297`). Any consumer that dedups by this id
  alone silently merges different responses. Explorer now requires id + identical curves.
- V11 ledger owner: the WP1.5 `proposed_patch.diff` is no longer needed for Explorer correctness
  (the score overlay is joined by the replayed artifact); applying it would only add canonical
  scores to the 27 same-run verify rows.
- Study owner: no primary `studies.sqlite3` exists for the 22 top-level `runs/study-*` packages in
  the night-arm layout; their attempts are found by package sha16 in the night-arm registries.
  9 study specs record no `policy`; those rows are labelled `study:unknown`, never guessed.

**2026-12-02 22:25 addendum (Horn Explorer v2):** `hornlab_search/gui/server.py` now also carries another lane's uncommitted `request-builder` block (+42 lines, `data_hw_stage`). Explorer owns only the 4 lines adding the `explorer/manifest` and `explorer/proposals` routes; stage that hunk alone (e.g. `git add -p`), do not commit the whole file on Explorer's behalf.

**2026-12-02 23:30 addendum (Horn Explorer features-v1):** add `hornlab_search/explorer/features.py` (new, untracked) to the Explorer commit manifest; also `docs/evidence/horn_explorer_wp2_2026-12-02/{04_compact_mainlobe_detail.jpg,bench_features.json}`. Decisions in ADR section 11. Not committed here because the integration lane holds shared docs staged in the index. Finding for the solver/config owner: 12,818 stored responses lack `meta.source_motion` (pre-WP5); Explorer treats them as `normal` by code history and labels it inferred.

**2026-12-02 23:40 addendum (Horn Explorer 3D preview):** `gui/server.py` Explorer block gains 3 more lines (`explorer/mesh` route); still stage only the Explorer hunks. Add `docs/evidence/horn_explorer_wp2_2026-12-02/05_detail_3d_preview.jpg` to the manifest.

**2026-12-02 pipeline addendum (Horn Explorer P0-P2):** add `hornlab_search/explorer/launchpad.py` (new) and `docs/plan/HORN_EXPLORER_PIPELINE_PLAN_2026-12-02.md` (new) and evidence `06-08_*.jpg` to the Explorer manifest. `gui/server.py` now has two Explorer hunks: the GET `explorer` block (obs resolver + mesh) and a new POST `explorer/{draft,save-draft}` block at the top of `App.post`; stage only those. New owner-approved (delegated) writable folder `examples/explorer/` is created on the first saved setup; it is empty now.

**2026-12-02 P4 addendum (Horn Explorer):** `gui/server.py` gains a third Explorer hunk in `App.__init__` (daemon thread `explorer-warm` that loads the published snapshot read-only; failures ignored) and the mesh route reads an optional `tris` cap (500..6000). Add evidence `09-11_*.jpg`. Observation for the GUI owner: on a fresh server the app waits ~9 s before the first page data request and `/api/lanes` took 8.6 s; both are outside the Explorer.

## 2026-12-02 - parent: SYS-18 detector sign/selection fix (closeout item 1)

`score.flag_off_axis_cancellation` now clamps each direction's drop at 0 dB relative to the on-axis band mean (`max(0, on_level - min)`) and reports `worst_direction = None` when no direction dips, so a direction ABOVE the on-axis level can no longer appear as a negative drop or out-rank a real dip (the recorded dedea434 shape: `-2.946` reported while `-4.793` was deeper). A crossover band with fewer than 5 stored samples returns SCREEN_ONLY / `NULL_DETECTOR_SPARSE_IN_WINDOW` / `proves_absence: false`; every result dict states `drop_convention`. Lane B's per-direction band-mean renormalisation was NOT adopted: it contradicts the documented on-axis-relative semantics, fails the existing SYS-18 tests, and no caller supplies self-normalised curves. Regression tests added in `tests/system/test_score.py` (18) beside `test_combine.py` (10): `28 passed`, exit 0; full `tests/system` exit 0. Residual: `render_report` still counts SCREEN_ONLY as winner-eligible, so a sparse-window row can be a sole winner; tightening that is an owner/contract decision.

File-hygiene observation (not fixed, another lane owns the bytes): `NOTES_FOR_SENIOR.md` is UTF-8 without BOM but carries one cp1252 byte `0x97` (em dash) at offset 155561, so strict UTF-8 readers and the `edit` tool reject the file. Append-only edits preserve it; a later owner can normalise that one byte.

## 2026-12-02 - parent: stage trace ids (closeout item 2)

`reference prepare` gains `--candidate-id`/`--screen-id`; `stage_horn_project`, `stage_reference_project` and `_stage` accept them, validate single-line labels (blank = absent, control characters refused), and add them to the RECORDED manifest `spec` only - `adapter_spec.json` (what BL reads) and BL argv stay untouched. `reference_prepare.json` records both. The GUI `hw-stage` `_stage_resolution` forwards them as `--candidate-id/--screen-id` when the payload carries them, so `data_hw_assembly`'s `screened` rung can now read real evidence. Remaining half: stage-form fields and "Use in system" pass-through (GUI lane; closeout row 8). Tests: `tests/system` -> 768 passed, 11 skipped, exit 0. Local commits (not pushed, logs pending the GUI-lane integration checkpoint): c80beede (SYS-18), d1e9b317 (trace ids).

**2026-12-02 P3 addendum (Horn Explorer):** `gui/server.py` Explorer hunks now also include POST `explorer/bayes-study` (creates a bo-study-v1.1 draft through `self._studies().create_study` with a deterministic idempotency key) and extra pre-imports in the `explorer-warm` thread. `server.py` also carries another lane's newer uncommitted edits; stage only the Explorer hunks. Saved Explorer setups now come as three files: `<name>.yaml`, `<name>.brief.yaml`, `<name>.explorer.json`.

**2026-12-02 P5 + commit (Horn Explorer):** lineage reader `launchpad.lineage()` added and shown on the detail and horn pages; the `obs` route adds a `lineage` field. Explorer committed with only the Explorer hunks of `gui/server.py` and Explorer entries in shared docs; the HW-GUI lane's pending edits in `server.py`, CONTINUITY, ISSUES, CODE_MAP and NOTES remain unstaged in the working tree.


## 2026-12-02 - Explorer design intelligence v2 (owner-requested plan; no implementation)
New proposed plan: docs/plan/HORN_EXPLORER_DESIGN_INTELLIGENCE_2026-12-02.md. Fresh audit at 238f8b9d, live pinned v2 metadata/query/detail, six targeted Explorer regressions passed. DI0-DI3 bounded CPU-only milestone; reuse S7/S8, native geometry and existing Explorer. Exact-host/source parity, missing features, failed blind retrieval, historical-brief vs preference mismatch and concurrent draft/save safety explicitly addressed. No solver, code, git or production changes. Parent integrator: add INDEX entry (PROPOSED) and CODE_MAP pointer in the authorized documentation commit, coordinate universal scoring/acoustic integrity and existing GUI owners, update CONTINUITY/ISSUES per AGENTS.md. Do not overwrite current shared-doc changes; no publication authorized by this handoff.

## 2026-12-02 - test performance / commit-workflow remediation (senior infra lane; no git mutation)

WP0 COORDINATION AND MEASUREMENT
- 2026-12-01 21:29-21:32: two external full suites were already running (parent PIDs 39988 and 31404, started 21:14:53 / 21:17:35, both with the canonical thread caps and `-n 6 --dist loadscope`). Neither was killed and no third suite was started while they ran; both exited by 21:50. A GUI, two visualization servers and a census job were also live.
- Snapshot 21:32: 24 logical cores, 31.7 GB RAM, 79.1% used, 36 Python processes, ~15.3 GB Python working set, CPU load 14%; no Julia process; nvidia-smi 681/8188 MiB, 31%. No current per-test timing artifact existed (only runs/integ_2026-11-13/ci_junit.xml).
- One controlled baseline was then run alone: `pytest -m "not slow and not gpu and not crosscheck and not native" -n 6 --dist loadscope -p no:cacheprovider --durations=25 --junitxml=runs/junit/baseline_2026-12-01.xml -q`. Evidence: runs/junit/baseline_2026-12-01.{log,xml}. Wall 1233.6 s (20.6 min), exit 3 at ~99% because a worker (`gw5`) went down and loadscope raised `KeyError: <WorkerController gw6>` (xdist INTERNALERROR). JUnit: 6899 cases, 4 setup errors in `tests/test_bo_metric_constraints.py` (`fit_metric_model` returns status `unavailable` because botorch/gpytorch are absent - reproduced serially in 2.3 s and unrelated to these edits), 1 worker-crash error, 1 internal error, 39 skipped, 2378.3 summed test-seconds. Top costs: hf_sync dry-run 158.20 s, bassbox 86.99 s, two directional_throat_bo_intake 67.58/49.12 s, closed_surface_lifecycle 53.27 s, research_snapshot 49.64 s, report_html 43.61 s, two search_campaign 38.77/37.28 s.
- 2026-12-02: a clean after-run is in progress with the same selection and a process-based CPU/RAM sampler; numbers will be appended when it lands.

NEW OWNER DIRECTION (2026-12-02, supersedes 2026-11-13)
- Meshing / native-geometry / real-solve work is a separate category and must not be part of the standard full OFFLINE run an agent does before committing. This supersedes the 2026-11-13 "I don't care about a slow profile, everything goes fast" decision in TEST_SUITE_OPTIMIZATION_2026-11-13.md Phase 1. It is a CATEGORY SEPARATION: no test is deleted, skipped, xfailed, weakened, and no tolerance changed.
- Implemented: `native` marker registered in pyproject.toml; `tests/conftest.py::pytest_collection_modifyitems` applies it to every `requires_mesher`/`requires_beat`/`requires_bempp`/`requires_build123d`/`requires_ribs` test plus the two ungated real-preview modules (`test_gui_preview_shape.py`, `test_gui_bridge_preview.py`). Standard selection is now `-m "not slow and not gpu and not crosscheck and not native"`; native runs with `-m native`. Collection: ALL 7188, NATIVE 316, STANDARD 6871. AGENTS.md Tests section carries the dated amendment. CI selection was deliberately left unchanged (CI installs no mesher/build123d); adding a separate CI native job needs dependency approval.

LANE A - expensive tests and fixtures (pinned interpreter, caps, serial):
- `tests/test_search_campaign.py`: module-scoped `families_with_brief_output` shared by two byte-identical `families --brief` CLI invocations (68.64 s -> 28.68 s, -40.0 s); the `brief=None` branch still runs its own invocation so no coverage was lost.
- `tests/test_mesh_build.py`: module-scoped `full_3000` read-only shared full-domain mesh; the two half-domain builds remain per-test (9.71 s -> 5.62 s).
- Verification: `--durations=10` on both files, EXIT=0, 86 passed, wall 213.4 s -> 136.5 s (-36%, measured under contention). No assertion changed; no conftest edit by Lane A.
- Not done (escalated): STEP export pair in `test_search_export_step.py` (needs a source-side export cache; a test-side cache would stop proving the run-dir -> STEP CLI path); 52 `make_runs(tmp_path)` calls via `tests/gui_verify_fixtures.py` in other lanes' files.

LANE B - CI, subprocess, scheduling:
- Root cause of the six ~180 s GUI bridge timeouts found: `hornlab_search/gui/data.py::_preview_config` resolved one config name through `list_configs()`, which runs the honest seed gate (`DesignSpace.from_config(load_config(p))`) for all 1304 configs (~0.53 s/config; 205.7 s for the first 390). Under pytest, `PYTEST_CURRENT_TEST` disables the disk cache, so every preview subprocess was cold. Reproduced: gui_preview.py killed at 221.4 s with empty stdout.
- Fix in `hornlab_search/gui/data.py` only: new cheap `_config_files` + `_config_name_index` (name/path/catalog_name, no geometry); `list_configs` reuses `_config_files`; `_preview_config` uses the index. Same command now 3.45 s with correct 2d/3d payload; real integration test untouched. Focused `tests/test_gui_bridge_preview.py` with `-p no:timeout`: 7 passed, 1143.80 s, EXIT=0; six preview tests 7.33/4.76/4.65/4.44/4.23/3.68 s.
- Scheduler benchmark (`tools/agent/bench_schedulers.py`, 211 tests, 2 workers, caps): loadscope 64.10-67.53 s vs worksteal 78.03-78.19 s (worksteal +21.7%). Keep loadscope.
- CI: `.github/workflows/ci.yml` and `docs.yml` gain per-ref concurrency with cancel-in-progress for PRs only (main pushes keep evidence), plus `--junitxml` + `--durations=0`, a job-summary timing table and `if: always()` timing-artifact upload (14-day retention). Shards deliberately not added: install dominates (~5 min) and would duplicate runner-minutes; shard only if measured test wall exceeds ~10 min.

LANE C - workflow and hermeticity:
- New `tools/agent/test_runner.py` (stdlib only): targeted slices, one locked full suite (runs/.locks/test_runner_full.lock, exit 3 on contention), caps in every mode, JUnit + duration report, `--mapped`, `--dry-run`, `--target native`. Verified: py_compile/--help/--target list/held-lock demo/dry-runs all EXIT=0.
- New `docs/guides/TEST_TARGETING_2026-12-01.md` (mapping, full-suite fallback, native category, amendment draft); CONTRIBUTING.md Tests section; dated reconciliation notes appended to both historical research docs.
- Hermeticity findings (not applied; other lanes' files): unguarded gitignored `runs/` reads at `tests/test_driver_catalog.py:35-39,323`, `tests/test_metrics_loading.py:41-44,449-450`, `tests/test_loading_policy.py:54,99-104`, `tests/test_mesh_source_cap.py:36-40,155-215,304-310`, `tests/test_mesh_source_cap_native.py:58-60,141-160,227-245`; owner-absolute and cross-worktree paths in `tests/system/test_assemble.py:19`, BL-root tests, `test_gui_hw_new.py:59`, `test_gui_hw_screen.py:44-45`, `probe.py:446`, `repo_health.py:32`, `tools/gui/browser_check.py:16`.

PARENT FIX (additional, low risk, verified):
- `tests/test_tools_hf_sync.py::test_push_dry_run_makes_no_network_call` was walking the real `runs/` tree through `_files("text")` because it did not repoint `RUNS_ROOT`; 55.38 s alone / 158.20 s in the 6-worker baseline. Added only `monkeypatch.setattr(hf_sync, "RUNS_ROOT", tmp_path / "runs")`; the real `_files`/`pack` path and the `calls == []` assertion are unchanged. Module now: 8 passed, EXIT=0, 1 s wall.

ESCALATIONS (NOT applied - need owner / owning lane):
1. `list_configs(ROOT)` cold seed gate is ~1114 s in a fresh pytest process, exceeding the repo's `timeout=900`. `test_bridge_cells_are_visible_but_preview_only` still fails on that path (and `test_gui.py`, `test_gui_integration_phases.py` call it). Agent B fixed only the preview lookup, by design. Options need review: precompute/cache the gate hermetically, gate only catalog-visible configs, or a documented separate lane. Do NOT simply raise the timeout.
2. `hornlab_search/design/.../grid.py:1682-1699` `_cross_row_min_distance` builds an O(N^2) temporary (~1.07 GB at N=6664) twice per config, 3.70 s per `directional_parent_v1` config x 43 configs. Blockwise min/cKDTree is promising but is a production geometry change - senior review first.
3. The 4 `test_bo_metric_constraints` setup errors are a missing optional-dependency capability (`botorch`/`gpytorch` unavailable in this venv), not caused by this work; no skip/xfail/tolerance was added. Decide whether to add a `[bayes]` CI job or document the gap.
4. Native category still runs in CI's ungated preview tests; a separate native CI job needs dependency approval.
5. Runner lock staleness (8 h / dead PID reclaim) and mapping breadth (leaf metrics/mesh paths map to whole slices) are owner decisions recorded in the guide.

INTEGRATOR HANDOFF (parent owns git; apply in the same commit as any push):
- CONTINUITY dated entry: "test-infra: separated native meshing/solve work into its own marker category; shared identical deterministic campaign and mesh fixtures; fixed GUI preview config-name lookup (221 s -> 3.5 s), hermetic hf_sync RUNS_ROOT (158 s -> 1 s), CI concurrency + timing artifacts, and added a locked central test runner with changed-path mapping. Collection 7188 total / 316 native / 6871 standard; no assertion, skip or tolerance changed."
- ISSUES lines: open the cold `list_configs` seed gate vs `timeout=900`; the O(N^2) grid cross-row temporary; missing bayes optional deps; native CI job dependency approval. Amendments `2026-12-01/02` in AGENTS.md and CONTRIBUTING.md are pending owner sign-off where marked.

## 2026-12-02 18:20 - parent integrator: PR #80 CI failure triage (evidence only, no code edits)

Verified HEAD/remote `238f8b9d`, branch `hornfab-all-2026-11-18`, nothing staged; the 29 modified tracked + untracked paths remain the other lanes' work. PR #80: OPEN / MERGEABLE / UNSTABLE, `test` fail 44m48s, `docs` pass. Fetched the failed check log (run 46903841302, job 143540446625) read-only with `gh run view ... --log-failed`; verbatim summary: `60 failed, 7012 passed, 151 skipped, 381 warnings, 25 errors in 2579.93s (0:42:59)`, exit 1.
85 FAILED/ERROR ids captured and grouped: 49 are missing gitignored `runs/` data in the CI checkout (runs/20261125T131111Z-verify-1f727a, directional_sculpt_v2/v3 banks, system_runs/woofer_seed_stage5_blfit, etc.); 6 are GUI bridge preview 180 s timeouts (cold `list_configs` seed gate - root cause and uncommitted `gui/data.py` fix are in the senior-infra section below); 1 is `capability_missing` in `test_study_production.py`; 29 are assertion/hash mismatches (`test_objective_v8` x2, `test_sculpted_rosse_generator` x3, research blind fixture hashes x2, `test_dataset_manifest` x2, `test_queue_fable_scout40` 24==18, `test_studies_cli_metric_canary` x4, and others). Exact per-test log: `%TEMP%/hornfab-ci-failed-20261202.log`.
The local comparison is still unavailable: a clean 6-worker suite (PID 26872, started 18:11:14, `-m "not slow and not gpu and not crosscheck and not native" --junitxml=runs/junit/after_2026-12-02.xml`) was already running from another lane. Its junitxml will carry the local ids. No second suite was started and no test, run, lock, GPU or worker was touched.
Handoff drift found: (1) the ATH `13_` rewrite is NOT held - it is published as `25ff6054` (`97644cb0` was amended into it) and the file matches HEAD with no pending diff; (2) the handoff P0 command predates the 2026-12-01 native-marker amendment, so the standard selection must add `and not native`; (3) a senior-infra lane has uncommitted CI/conftest/pyproject/GUI-preview work plus an INTEGRATOR HANDOFF in this file awaiting owner sign-off.
Owner decisions needed before P0 can close: (a) hermetic fixtures vs a CI data restore for the 49 checkout-dependent tests; (b) disposition of the 29 actual assertion/hash mismatches; (c) sign-off on the senior-infra lane's pending CONTINUITY/ISSUES/AGENTS/CONTRIBUTING entries and the native-CI dependency question. No assertion, skip or tolerance was weakened; no merge or push was performed.
## 2026-12-02 18:35 - parent integrator: local suite landed, CI/local cross-reference

The other lane's clean after-run finished at 18:28:18. `runs/junit/after_2026-12-02.xml`: 6935 cases, 73 failed/errored, 39 skipped; no `node down` / `INTERNALERROR` / `WorkerController` line in `after_2026-12-02.log` (unlike the earlier red run). 62 of the 73 are the missing optional `botorch`/`gpytorch` engine (55 direct, 7 downstream `unavailable`/`all_arms_failed`); 11 are genuine assertion/key mismatches.
Normalised id sets: CI 85, local 73, common 15, local-only 58, CI-only 70. The environments are complementary: CI has botorch but no gitignored `runs/` data; local has the data but no botorch. Only the 15 common ids reproduce in both and need owner disposition. Full grouped dossier with all ids: `%TEMP%/hornfab-p0-dossier-20261202.md`.
No second suite was started; no test, lock, run, GPU or worker was touched; nothing staged or pushed. A review-only CONTINUITY/ISSUES patch for the senior-infra handoff is at `%TEMP%/hornfab-infra-docs-proposal-20261202.patch` and has NOT been applied.
### 2026-12-02 addendum - final measured outcome (controlled runs, same pinned interpreter, caps, -n 6 --dist loadscope)
- Baseline (before fixture/category/hf_sync fixes): wall **1233.6 s = 20.6 min**, exit 3 (xdist worker crash), 6899 junit cases, 76 bad, 39 skipped, 2378.3 summed test-seconds. Evidence `runs/junit/baseline_2026-12-01.{xml,log}`.
- Intermediate (fixture + GUI preview + hf_sync fixes, before the last native reclassification): wall **1025.2 s = 17.1 min**, exit 1, 6935 cases, 73 bad, 39 skipped, 2582.1 summed test-seconds. Evidence `runs/junit/after_2026-12-02.{xml,log}`.
- Final (add `test_gui_sandbox_explore.py` to native; its `list_configs` seed gate alone was 751.64 s of critical path): wall **503.9 s = 8.4 min**, exit 1, 6928 cases, 73 bad, 39 skipped, 2571.4 summed test-seconds. Evidence `runs/junit/final_2026-12-02.{xml,log}`.
- Improvement: **2.45x faster wall (-59%)**; **0 new failing tests vs baseline**, 3 resolved (worker-crash internal error + two GUI tests). ~50 of the 73 bad cases are `Unavailable: metric model fit refused: capability_missing` from missing optional BoTorch/gpytorch in this venv; 4 are the `test_bo_metric_constraints` setup errors with the same cause. No skip, xfail, tolerance or assertion was changed anywhere.
- Peak resources (final, 154 samples): **RAM 91.1%, CPU 87%, Python working set 14.3 GB** on a 24-core / 31.7 GB box. Baseline peak sampler failed; the partial sample before failure was 81.7% RAM / 56% CPU / 4.84 GB. No Julia process or GPU campaign was involved.
- Remaining critical path (final, per-test): bassbox 107.91 s, directional_throat_bo_intake 70.25 s, parameter_study 52.05 s, report_html 50.15 s, search_campaign 49.00/48.76 s, pipeline_prefetch 47.04 s. Targets: routine validation under 1 min (achieved for targeted slices: hf_sync 1 s, campaign+mesh 136.5 s), full local offline 3-5 min (**not achieved: 8.4 min**), full CI 5-10 min (CI diff adds timing artifacts; actual CI minutes not measured on GitHub). Do not claim the 3-5 min target.
- Collection after final reclassification: NATIVE 323, STANDARD 6921 (ALL fluctuates with other lanes' concurrent edits). The 15 tests in `test_gui_sandbox_explore.py` moved by marker, not deletion; they still run under `-m native`.

### 2026-12-02 - failure-analysis handoff written
- New `docs/handoffs/TEST_FAILURES_HANDOFF_2026-12-02.md` lists all 73 bad cases from `runs/junit/final_2026-12-02.xml`, grouped by root cause with file:line evidence and a senior-agent work order. 62 are the optional BoTorch/gpytorch capability gap; 3 frozen-contract/objective-version pin drift; 2 example/queue data drift; 3 scientific envelope/generated-history questions; 1 safety guard (`study_jobs.py::subprocess.Popen`); 1 size-policy gate on an unloadable config; 1 cache-producer inventory.
- Verified serially (`runs/junit/failure_traces.txt`): all 20 non-BoTorch failures reproduce identically. Baseline had 76 bad, final 73, 0 new IDs. No skip/xfail/tolerance/assertion change was used.
- Integrator: add an INDEX line for the new handoff doc in the same commit; do not let any group be "fixed" by weakening a guard or pin without the owner decision recorded in the handoff.

## 2026-12-02 18:55 - parent integrator: CI/fresh-clone data plan (proposal only, no repo edits)

The 28.6 MB archive manifest is evidence-only and cannot restore CI: it states the data is regenerable from gitignored `runs/`. The CI failure set names only 12 unique missing paths (2,879,007 bytes / ~2.88 MB), hash-locked in `%TEMP%/hornfab-ci-data-plan-20261202.md`; ~15 test modules reference those run ids. Two options: (A) commit the 12 files as `tests/fixtures/runs_minimal/` with a hash manifest and repoint module path constants - makes any fresh clone self-sufficient, recommended for the collaborator handoff; (B) a CI-only hash-verified tarball restore, which leaves the collaborator's clone red. Verification: run the 49 tests against the fixture tree to discover transitive reads; the owner-absolute Boundary Lab path in `test_assemble.py` and the 6 preview timeouts are separate issues. Owner decision pending; no test, config or git state was changed.
## 2026-12-02 - Design Intelligence execution package written (plan only; no code)
Step-by-step form of docs/plan/HORN_EXPLORER_DESIGN_INTELLIGENCE_2026-12-02.md: docs/plan/design_intelligence_2026-12-02/ (README, 00 runbook, 01 architecture+contracts, 02 rulebook di-rules-v1, 03/04/05 agent briefs, 06 DI4-DI9, 07 acceptance). Spec gained a pointer line and section 12 status table. No code, test, run, server or git change.
Cross-lane intents for when DI starts (owners please note, nothing applied): one dispatcher branch in gui/server.py under /api/explorer/di/ (beside the HW lane's hunk); DI consumes universal-scoring R2/R3/R4 outputs and never edits them; explorer.js gains Improve/History tabs (own injected CSS, app.css untouched); companion index under runs/explorer/di/<generation>/.
Integrator: INDEX line for the package and CODE_MAP entry for hornlab_search/design_intelligence/ are pending (INDEX.md is dirty with other lanes' work, so not edited here).

## 2026-12-02 19:15 - parent integrator: CI fixture bundle verified (read-only)

Built a minimal shadow checkout in `%TEMP%/hornfab-shadow-min-20261202` and ran the exact 49 checkout-dependent ids iteratively, then captured all opened data files with a Python audit hook and rebuilt the shadow with only those files: **49/49 pass, no FAILED/ERROR**. Requirement is 100 files / 21.79 MB (99 under `runs/`, 1 under `system_runs/`), hash-locked in `%TEMP%/hornfab-runs-minimal-manifest.tsv`; two warm-start run dirs need to exist (empty placeholders suffice); `drivers/catalog/` is already tracked. Owner chose plan A (committed `tests/fixtures/runs_minimal/` + repoint ~15 modules), detailed in `%TEMP%/hornfab-ci-data-plan-20261202.md`. No repo file, test, fixture, lock or git state was changed by the verification; the bundle has not been committed.
## 2026-12-02 - DI lane Session 1 started (coordination note, append-only)
DI lane (Design Intelligence) began Session 1 at HEAD 0834d152. It will CREATE ONLY:
hornlab_search/design_intelligence/{__init__,contracts,refs,http,service,__main__,diagnose,mechanisms,
evidence,recommend,plan,lineage,descriptors,operators,precedents,census,index_build}.py;
tests/test_di_{contracts,service_api,diagnose,evidence,recommend_plan,lineage,operators,precedents,census}.py;
tests/di_fixtures.py; tests/data/di/**; docs/evidence/design_intelligence_2026-12-02/**;
docs/handoffs/design_intelligence/HANDOFF_01_2026-12-02.md. It will add ONE hunk to hornlab_search/gui/
server.py under /api/explorer/di/ beside the HW lane's hunk (parent adds it in Session 3 only, staged with
git add -p taking only that hunk). It consumes (never edits) universal-scoring outputs (R2/R3/R4) and
other lanes' evidence. It never touches runs/.gpu.lock, runs/.cpu.lane.lock, port 8765, or the live
horn6h_2026-12-02 night. No GPU job, no BEM solve, no mesh build. DI-owned shared-doc hunks (INDEX/
CONTINUITY/ISSUES) are staged hunk-by-hunk only.

## 2026-12-02 21:40 - Design Intelligence DI0: build_scoring_view supports objective versions 1-9 only (v10/v11 historical goals unresolved)
Context: DI0 step 0.3 V-06, file hornlab_search/targets/scoring_view.py:55 `_SUPPORTED_VERSIONS = (1,2,3,4,5,6,7,8,9)`, reached via `gui/data.py::_cfg_scoring_view`.
Evidence: `.venv\Scripts\python.exe -c "from hornlab_search.targets import scoring_view as SV; print(SV._as_version(11), SV._as_version(9))"` -> `None 9`; `_cfg_scoring_view(runs/20261120T185832Z-verify-e5de4a)` (v11, FAV-001) -> None; `_cfg_scoring_view(runs/20261117T190640Z-screen-643de7)` (v9) -> full dict with coverage + profile. Version census of top-level runs/: 466 v1, 7 v2, 85 v3, 123 v4, 7 v5, 12 v6, 269 v7, 4 v9, 79 v10, 585 v11.
Rule involved: DI spec (HORN_EXPLORER_DESIGN_INTELLIGENCE_2026-12-02.md reconciliation bullet 1 "Historical scoring view still uses targets/scoring_view.py::build_scoring_view"); DI runbook decision table row "scoring_view returns None for a run -> goal unresolved"; 01 section 4.2 historical_brief.
What I did: applied the decision table (historical goal status "unresolved" for v10/v11 runs; diagnosis then insufficient_evidence; selection/explicit goals still work). No scoring code touched (other lane's file).
Proposed change (for the owning scoring lane): extend `build_scoring_view` (or add `build_scoring_view_v10`) to assemble the v10/v11 display payload from the same raw target/objective/weights, or publish the v11 target-profile arrays the universal-scoring pilot already builds, so the Explorer historical goal is resolvable for the 664 v10/v11 runs.
Owner decision needed: yes; is extending the scoring view for v10/v11 in scope for a scoring lane, and should DI treat FAV-001 (v11) historical goal as permanently unresolved for the DI3 milestone?

## 2026-12-03 - parent integrator: NOTES reconciliation (status only; no earlier block rewritten)

Append-only reconciliation of the pending cross-lane requests recorded above, checked against the tree at
`39f24fde`. This entry adds no new request and edits no other lane's file; it only says what is applied, what is
open and who owns it.

### Closed

- **`system/score.py` P0-7 (dips sign/selection), requested 2026-12-01 by Lane B** - applied in `c80beede` in
  the on-axis-relative form, not the band-mean renormalisation proposed above. Current code
  (`score.py:456-579`): `drop_convention` is stated on every result, a band with fewer than 5 stored samples
  returns `SCREEN_ONLY` / `NULL_DETECTOR_SPARSE_IN_WINDOW` / `proves_absence: false`, and
  `dips[key] = max(0.0, on_level - min(finite))`, so a direction ABOVE the on-axis band mean can neither report
  a negative drop nor out-rank a real dip. Lane B's `mean(finite) - min(finite)` variant was NOT adopted: it
  contradicts the documented on-axis-relative semantics and fails the SYS-18 tests. Re-verified at `39f24fde`
  with `pytest tests/system/test_score.py tests/system/test_combine.py -q -p no:cacheprovider` -> `28 passed`,
  exit 0.
  - **Residual open, owner/contract:** `_INELIGIBLE_PREFIXES = ("FAIL", "REFUSED", "BLOCKED",
    "PHASE_UNAVAILABLE")` (`score.py:57`) does not include `SCREEN_ONLY`, so a sparse-window row can still be a
    sole winner in `render_report`. That changes report semantics, so it was left to the owner.
- **Lane B GUI note (v1 and v2 study reports share the glob), requested 2026-12-01** - handled in `39f24fde`.
  `data_hw_assembly._study_row` / `_study_reports` key on `metrics_schema`, publish the v2 row as the headline and
  list a same-case v1 file under `superseded`; the legacy `acoustic_slopes` / `directivity_step_db` fields are
  already labelled superseded in `crossover_study.py`.

### Still open (owner in brackets; nothing applied here)

1. `docs/evidence/horn_woofer_system_2026-11-30/replay_calibration.py` fixed path and synthetic identity
   [evidence owner] - NOT applied. At `39f24fde` the file still has `HORN = REPO_ROOT / HORN_REL` (line 77) and
   `DRIVER_ID = "SYNTHETIC-DEMO-1IN ..."` (line 100), with no `scenario="SYNTHETIC_DRIVER_SCENARIO"` and no
   `require_installed_asset_matches` call. The decision remains (a) keep it as a labelled historical synthetic
   demo and print `assumptions["installed_asset_check"] = NOT_PERFORMED`, or (b) add the real horn/assembly
   identity linkage first and then apply the hunk. The folder's scores are now tagged SUPERSEDED (`99b12ba7`), so
   (a) plus a supersede cross-reference is the cheapest honest route; the file itself was not touched.
2. `system/dsp.py::channel_for_excitation` [parent] - NOT applied. The duplicate still sits at
   `crossover_study.py:1585` beside `reference.py:1296 _channel_for`. Both agree today; divergence risk only.
3. `tools/analysis/v11_evidence_ledger.py` verify-tier replay [ledger owner] - NOT applied; 27 rows still replay
   the screen sibling for a verify tier.
4. Cold `list_configs` seed gate vs `timeout=900` [owner decision] - only the preview lookup was fixed; the full
   gate remains open (escalation 1 below).
5. O(N^2) grid cross-row temporary, missing `botorch`/`gpytorch`, native CI job, `test_runner` lock/mapping
   [owner] - all four escalations unchanged (items 2-5 below).
6. CI fixture bundle, plan A chosen by the owner [parent] - verified 49/49 in a shadow checkout (100 files /
   21.79 MB), bundle NOT committed and about 15 modules not repointed.
7. DI0 `scoring_view` v10/v11 [scoring lane owner] - unchanged; 664 v10/v11 runs still resolve no historical goal.

## 2026-12-03 01:00 - Design Intelligence Session 2: server.py DI hunk and blind retrieval result

Context: gui/server.py; DI runbook I1 and 01 section 5; rulebook 02 section 3.
Evidence: `git diff --stat hornlab_search/gui/server.py` -> 1 file changed, **8 insertions(+)**, no
deletions. GET branch inside the pinned `head == "explorer"` block (after `snap` is loaded, before
`meta`): `if parts[:2] == ["explorer", "di"]: return DIH.get(self.root, snap, parts[2:], q)`.
POST branch before bayes-study: `if head == "explorer" and parts[:2] == ["explorer", "di"]:
return DIH.post(self.root, parts[2:], body or {})`. Nothing else in the file.
Rule involved: 01 section 5 (one DI hunk, parent only; coexist with the HW lane), 02 section 3.
What I did: added the two branches only. V-03's "uncommitted 42-line HW hunk" is historical: that hunk
is committed (6b475b8d) and server.py was clean at session start, so this is now the only uncommitted
change in that file. Blind retrieval set (20 cases, withheld in DI0) run once against the research
packet: required-id recall@5 = 6/35 = 0.1714, forbidden leaks = 1 (KH-001 on B-01), floor 0.80 ->
**not validated**. The set is burned as a regression set; no tuning on it.
Proposed change (for the GUI lane, not applied): read `capabilities.research_index.retrieval`
(status `not_validated`, recall 0.1714) and show "advisory: retrieval not validated" beside evidence.
Owner decision needed: no (the capability flag is already exposed; the GUI label is Session 3 work).

## 2026-12-03 01:15 - Design Intelligence Session 2: cross-lane requests and plan-text corrections

Context: DI1 diagnosis (Agent A) on the pinned generation, rulebook 02 sections 1 and 4.
Evidence:
1. `integrator diag: 0.6238324625` for the analytic loading-deficit fixture with coverage 1.0
   (0.3*ln(8)); the brief 03 text quotes "0.6236" - a digit transposition. The equality test uses the
   measured value; no tolerance changed.
2. Pilot category 4 (`ec561c920d47`, `runs/20261124T084536Z-screen-2d02b3`): the run config's seed
   reproduces `e85cdd7c61f6`, not the stored design, so the Launchpad seed gate refuses and the
   operator route is `not_supported` with the plain reason. The gate is correct; do not weaken it.
3. explorer/query.py has no public per-bin corridor result carrying the censor flags;
   `corridor_eval` returns aggregates only. Agent A reproduces the per-bin states locally and
   equality-tests them against `_corridor_rows`.
Rule involved: AGENTS rule 5 (only your own files), 02 section 1 (no new thresholds), 01 section 8
(Explorer owns query.py).
What I did: did NOT edit explorer/query.py; recorded the request. DI works without the wrapper.
Proposed change (for the Explorer lane): expose a small public per-bin wrapper around
`_corridor_rows` that returns each in-band bin's state, lo/hi and censored flag, with a docstring
saying it is the display-truth equivalent of `corridor_eval`. No scoring change.
Owner decision needed: no (optional Explorer-lane API improvement).


## 2026-12-03 (six-hour discovery night, executed)

- `verify` rejects `--size-policy-exception` (`unrecognized arguments`, exit 2) while `run`/`search`
  accept it. A night job that passes the flag to `verify` fails in ~2 s; the size policy is not
  consulted by `verify`. Asymmetric CLI surface, owning lane to decide the fix.
- Resumed FAV008 v2 run (`runs/20261203T023110Z-screen-a1df06`, 2 resumes) wrote 120 `search.ndjson`
  rows with `cached: False` everywhere and 0 duplicate design hashes, while the process reported
  `budget counts: valid ... 108 valid of 175`, `attempts 108/120`, `stop: strict_draw_cap`. The 12-row
  difference is unexplained; `strict_draw_cap` needs a look before it is trusted for budget accounting.
- New generator `fav008_roll_v2_family` (only three widened entry/exit caps, kernel untouched, own
  digest `3afbe434...`, v1 digest `9094e3db...` pinned, not BO-admitted) is untracked and uncommitted.
  Evidence: `docs/evidence/sixh_night_2026-12-02/README.md`. No queue YAML committed; the night file
  is local (`runs/nights/horn6h_2026-12-02.yaml`).


## 2026-12-03 (continuation: FAV008 v3 low-side arm; commit/push)

- Grounding check after invoking `hornlab-typology-research`: a **bounds tweak to an EXISTING
  typology** needs no dossier. `fav008_roll_v2_family` / `fav008_roll_v3_family` add no new typology,
  no new name, no shape-law or knob-name change; `_fav008_roll_v1.py` is untouched. The family has no
  published reference (KH-033: no typology card, no source, no acoustic authority) and **no dossier
  exists in `docs/research/typologies/`**, so there are no documented knob ranges to re-check against.
  The range extension is instead validated empirically: kernel guard scan (floor `rho_v > 3.0`),
  self-approach scan (min 8.539 mm vs 8.0 mm guard, 240/240 feasible), v1=v2=v3 record-digest parity,
  offline tests, `shape_check`, `campaign_size_policy`, and one bounded GPU arm which returned a null
  result. Both modules are labelled research adapters; nothing ships under a new name and no acoustic
  claim is attached (R9). `docs/evidence/fav008_v3_2026-12-03/README.md`.
- GPU hygiene correction (honest): neither `queue.ps1`, `launch_detached.ps1`, nor
  `run_campaign_night.py` exports `HORNLAB_GPU_LOCK=refuse`, and I did not set it for the
  `horn6h_2026-12-02` or `fav008_v3_2026-12-03` nights, so the lock ran at its `warn` default. What
  actually protected the single-GPU invariant was: locks verified free before launch,
  `tools/night_status.py` re-check, one detached controller at a time, strictly sequential jobs inside
  `run_campaign_night.py`, `gpu-clean` pre/post per job, and no other GPU work launched concurrently.
  Future nights should add `-ScriptArgs` env or a per-job `env: {HORNLAB_GPU_LOCK: refuse}`.
- `fav008_roll_v1` has no FAMILY_LAWS section and KH-033 has no knob-range table; `g_rho_v_mm`'s
  physical identity (mouth-side V rim rollover radius) was read from `_fav008_roll_v1.py:40,44`, and
  the only numeric floor is the shared `2t+2 = 8 mm` self-approach rule (`grid.py:680-695`) plus the
  `lame_shell` sampled-Jacobian checks; shell `global_self_intersection` is NOT_CHECKED.
- N10 recorded: opening `g_rho_v_mm` [12,28] -> [6,28] on `fav008_roll_v3` produced no design below
  13.2 mm and no J gain (60 valid, sigma 0.10, seeded at the v2 plateau); the earlier 3/6 pin at the
  12 mm wall was a small-sample artefact, not a binding optimum.


## 2026-12-03 21:55 - Design Intelligence DI3b: stop on repeated PowerShell parser error; plan digest discrepancy
Context: Session 3; parent browser demo and plan-digest acceptance. HEAD 9a464d87; generation 20261202T041828Z-9eea76d0b9.
Evidence: two read-only rg calls used Bash-style brace expansion under PowerShell (first explorer{,_di}.js, second {contracts,plan,service,__main__}.py). Terminal output, respectively:
```text
Missing expression after unary operator ','.
Unexpected token '_di' in expression or statement.
Missing argument in parameter list.
FullyQualifiedErrorId : MissingArgument
```
The first command was corrected; the same shell-expansion mistake occurred again. Per owner stop rule, no third diagnostic attempt.
Separate G3 blocker: the independently downloaded Session 3 FAV-001 selection plan equals the API response, approval false, but the direct digest recomputation yielded:
```text
download_api_equal True digest 932c5fdf1b567afb66bc999625789711b457df5d706cc9d7c69104b539b589d9 recorded 55f9837c0148e789a7914fbdfbb7bd3a7740343ce439f61a576684a6904041e4 approval {'required': 'owner', 'granted': False}
```
Command used contracts.digest(x, _extra_exempt=('plan_digest',)) on the downloaded JSON. Previous continuation reported a match for this recorded digest; the discrepancy is unresolved, not proof of a faulty digest algorithm. Parent/Agent A must inspect canonicalization and test the exact downloaded artifact before accepting plan integrity.
Rule involved: AGENTS rules 6/8, owner same-error-twice stop rule, 07 demo step 7. No change to contracts, no score rewrite, no job launch. G3 NOT PASSED.
Other lane request: scoring owner to implement and test versioned v10/v11 historical scoring views (no alternate parser); Agent B to establish reviewed matched-control evidence; parent to address freshness-safe cache and performance. Owner decision: accept scoped index or authorize full-fleet build later; retain advisory retrieval; decide whether to approve a partial checkpoint commit rather than claim the milestone.
What I did: stopped diagnostic work, documented the partial session. No git stage/commit/push. Session 3 handoff and evidence README record actual results.


## 2026-12-03 (late) - DI3b resumed: plan integrity resolved, remaining G3 blockers
Context: owner resumed after HANDOFF_03 stop. The raw HTTP JSON recomputes to the recorded digest; JS JSON.stringify had changed integral float tokens (700.0 -> 700). Preserved the canonical contract and original HTTP text for download/copy. Fresh browser download is byte-identical; independently recomputed digest 69325a6fee4bae1913830bf611f7a6b8f6100e1b1d4d421db97eaba2172ff0e6 matches recorded; approval false, launch never_from_this_object. /api/jobs before/after hash identical (640f0b068797c2afc124c24a1178a77220cce2463fdfee4fc866f4ae24d43720). 14/14 pilot response SHA prefixes unchanged. Added per-action latest guard, keyboard close/focus restoration, and one fresh Improve call in precedents. 460 targeted tests green, final 97 GUI/Explorer green. 14 pilots and 24 automated route/viewport/theme checks passed. Exact Python browser_check unavailable (pinned venv has no Playwright, greenlet or pyee); Node driver alternative, no dependencies installed.
Authority artifact correctly refused after a package source edit; refreshed the same 19 runs/four keys in 96.951 s with lanes idle, manifest 687d94bd6b9bbeaa953e0635475a9c7ca59eff260123b4e2baa8b9c7e3421827; L5=L6=0. No full-fleet build, mesh or solve. No changed contract.
Remaining: scoring lane v10/v11 historical goal reconstruction; Agent B reviewed matched-control and brief identity; research/DI parent freshness-safe request performance; exact browser_check and manual visual review. G3 NOT PASSED; no DI4/5 release. See HANDOFF_03 continuation and evidence README.


## 2026-12-05 — DI3b revalidation; cross-lane requests (G3 remains blocked)
Historical v10/v11 scoring-view support remains owned by scoring lane. DI parent verified typed refusal and will not add a parallel parser. Research owner/Agent A: prior profiled 7.208 s Improve includes evidence.attach 4.099 s, literature.query 3.084 s, repeated _index_info 2.151 s; retain source freshness and all required evidence. Agent B: catalog_for 2.125 s, _host 1.060 s, catalog build 0.959 s; preserve source identity, and review matched-control admission (L5=L6=0). Agent C dispatched but no completion/report; dedicated PID 74368 stopped, no edits attributed. Pinned venv Playwright unavailable. See docs/handoffs/design_intelligence/HANDOFF_03_ADDENDUM_2026-12-05.md. Parent browser replay 8 captures, no console errors, raw plan digest/jobs unchanged. No milestone commit/push.


## 2026-12-05 - DI3c tested parent patch held; authority and routing blockers
Agent A named OpenCode dispatch PID 73276 had no events/report and zero-length log; stopped only verified child, wrapper exit -1. Same failure pattern as prior Agent C; S/B not launched. Preset doctor exit 0 but CLI agent list only generic agents. Parent request-local index reuse patch passed 22 focused and 629 expanded offline tests (2 standard deselections; exit 0); 24/24 Python313 browser checks on baseline exit 0. Direct-finding real-horn comparison: identical canonical output, 2 -> 1 index loads, 110 artifact hashes/mtimes unchanged. Package-wide source SHA in operators.authority_identity invalidates authority after any Python edit. Patch saved and only two owned source/test files restored; restored FAV-001 has three precedent and two plan actions (exit 0). Owner request: explicitly authorize coordinated bounded 19-run/four-key authority refresh and cross-lane scoring/research edits; resolve specialist routing. No stale fallback, no fleet rebuild. See docs/handoffs/design_intelligence/HANDOFF_03C_2026-12-05.md and scratch/di_2026-12-05_stabilize/. G3 NOT PASSED; no milestone commit or push.

## 2026-12-05 - DI3c resumed under owner delegation; G3 still blocked
Direct orchestration after prior repeated specialist dispatch failure; canonical v10/v11 display and frozen research provenance, request-local index/P4 reuse implemented. 718 selected tests pass. Authorized exact 19-run/four-key refresh exit 0; three admitted authority identities match, fourth CAD refusal identical; 104 historical/snapshot files unchanged. Real v11 parity two cases, v10 fixtures only, six fresh API reports, fresh 14 pilot opens, 24/24 matrix and exact browser checker, 8/8 demo; digest/jobs verified. 92 matched HTTP responses 200; three warm route budgets still fail (2529/2551/2659 ms), all cold-first pass. Network Explorer p95 -12.15% with exact manifest/query parity, dispatcher +12.16% retained. Prior blind retrieval advisory; L5=L6=0, no DI6. [Handoff](docs/handoffs/design_intelligence/HANDOFF_03C_RESUME_2026-12-05.md); scratch/di_2026-12-05_finish/. Next work needs freshness-safe latency reduction and matched-control evidence, not a relaxed gate. No staging, commit, push, solve, mesh, job, production restart or full-fleet rebuild.

## 2026-12-05 — Session 4 G3 prerequisite recheck
Fresh checkout: 377 targeted tests pass; eight browser steps complete with matching plan digest and unchanged jobs. Warm p95 Improve 1280.047 ms versus 1000 ms is the remaining unmodified-route budget miss. Precedents and Plan meet their budgets in this run. Isolated exact-text YAML and request-local path reuse prototype: Improve 870.865 ms, nine canonical pilot payloads match excluding plan creation time, 26 targeted tests pass. Existing source and authority artifact were preserved. Resume requires scoped authorization to refresh the 19-run/four-key authority index after integration, and compatible scientific evidence for the absent category-11 pilot and reviewed matched controls. [Session 4 G3 checkpoint](docs/handoffs/design_intelligence/HANDOFF_03D_SESSION4_G3_2026-12-05.md). No stage, commit, push, launch, solve, mesh build, refresh, or GUI restart. DI4 onward remains at the G3 gate.

## 2026-12-05 — Session 4 authorized G3 continuation
Integrated exact-text YAML reuse and request-local corpus-path reuse. Tests 379 and 166 passed. Authorized 19-run/four-key refresh completed in 110.261 s with three exact authority entries, one identical CAD refusal, and 104 archived artifacts hash/size/mtime unchanged. Integrated Improve/Precedents warm p95 1772.557/1892.371 ms miss their budgets. Paired in-process Improve p95 fell from 1232.538 to 815.641 ms with 12 identical payloads. Eight browser steps, plan digest and jobs invariance passed. Category 11 is the archived CAD multicell 50fef832c23a; Improve does not surface cad_body. Six WP3 candidates lack reviewed matched-control admission. [Continuation](docs/handoffs/design_intelligence/HANDOFF_03E_SESSION4_G3_REFRESH_2026-12-05.md). G3 remains open; DI4/5 held; L5=L6=0 and neither ML threshold met. No stage, commit, push, solve, mesh build or job launch.

## 2026-12-05 — DI UI readiness review
Fixed finding-specific DI/loading charts, mobile and tablet chart placement, selected-finding button state, plan focus and close controls, and missing-horn versus missing-generation messages. 123 offline tests, 14/14 archived browser opens, and 24/24 responsive tab/theme cases passed. Additional browser checks covered explicit goals, layout, focus, download digest, copy handler, and stale generation; jobs response unchanged. Authority identity reverified without rebuild. Capability and status docs reconciled. G3 remains open on warm Improve/Precedents performance, typed CAD refusal presentation and reviewed matched controls. Real v10 archive validation remains open. No stage, commit, push, job launch, solve, mesh build, or production restart by this review.

## 2026-12-05 — DI GUI-first continuation
DI5 development backend and transaction/recovery tests: docs/handoffs/design_intelligence/HANDOFF_DI5_DEVELOPMENT_2026-12-05.md. G3 release HOLD; no new index refresh or mesh dry-run authorization. Exact source authority refusal retained. No save capability promotion, jobs, production restart or push.

## 2026-12-05 — G3 Explorer query p95 repeated failure; execution stopped

Two completed runs of the same 20-pair query_network_ab.py (same script SHA256 6fcc22e5223d6976aad2ddd85358cb59e4c2a63365ff8a6187182252d0094ee3) exceeded the +10% search regression limit. The second run already existed in the shared checkout when this continuation started. The per-route DI budgets have a separate earlier pass. No third timing run was made.

| Actual loopback p95 | Reference | Candidate | Change |
|---|---:|---:|---:|
| [First sample](docs/evidence/design_intelligence_2026-12-02/g3_workflow/query_network_ab.json) | 43.508 ms | 58.901 ms | +35.38% |
| [Second sample](scratch/di_wave1_f5eb2a254360428aaa2c46005b80328c/query_network_ab.json) | 121.034 ms | 138.764 ms | +14.65% |

Recorded command for the second harness: .venv\Scripts\python.exe scratch/di_wave1_f5eb2a254360428aaa2c46005b80328c/query_network_ab.py . Raw second report fields:

```text
regression_pct                       : 14.6486232281368
manifest_byte_equal                  : True
query_equal_except_top_level_latency : True
manifest_sha256                      : 0d752313d3552d51f2c6f357ef8c7b9862d51a95a1795a65f7710439033e9c88
```

[Instrumented controls](scratch/di_wave1_f5eb2a254360428aaa2c46005b80328c/query_diagnostic.json) gave -3.56% for same-code A/A and -7.26% for swapped-listener A/B. These comparisons do not establish the cause of the two failed uninstrumented runs. Both dispatchers import the same working-tree query module. The senior decision is how to isolate query computation from dispatcher and machine variance in a follow-up while retaining the original acceptance limit. Keep G3 on hold. Working-tree DI4/DI5 development has advanced separately; see the [development handoff](docs/handoffs/design_intelligence/HANDOFF_DI5_DEVELOPMENT_2026-12-05.md) before resuming. No application edits, staging, commit, push, refresh, production restart or job launch in this continuation.


## 2026-12-07 - Dec 11 DI sprint kickoff: delegation stopped, baseline red
Remote parent read roadmap/sprint; HEAD 755f4706, no staged paths, CPU/GPU lanes idle. Ledger `docs/evidence/design_intelligence_2026-12-02/dec11_sprint/TASK_LEDGER.md`. Fresh exact offline baseline 239 pass/1 fail, exit 1: `test_adjacent_plans_can_publish` raised `path_outside_root` at experiment_setup.py:91 under adjacent fixture publication; Node exit 0. OpenCode CLI lists no named specialists; Codex 0.63 read-only smoke returned model_not_in_accessible_catalog twice (gpt-6.2-sol, gpt-5.2-codex). Per stop rule, do not retry same backend; parent sequential fallback, no workers credited. No commit/refresh/native/save/solve/job authorized or executed. G3 HOLD.


## 2026-12-07 ET - DI S00 repeated containment error, stop rule
Sole RDC session, no delegated agents. Prior S00 test_adjacent_plans_can_publish failed path_outside_root in _within; isolated recheck passed. Applied provisional canonical root check and regression test, then same error recurred in test_same_plan_simultaneous_publication. Actual output: 1 failed, 15 passed in 1.97s. See docs/evidence/design_intelligence_2026-12-02/dec11_sprint/s00_containment.log and .xml/.exit; ledger updated. Source/test original bytes preserved in scratch/di_s00_containment_2026-12-07/. AGENTS rule 8: stop this line; no third attempt or weaker containment. S00 BLOCKED, sequential dependencies held; local checkpoint commit not approved. G3 HOLD. No refresh, job, mesh, save, commit, push or GUI restart.

## 2026-12-07 23:26 ET - DI preservation commit made by Claude session (owner-approved, local only)
For the active Dec 11 sprint agent: S00's held local preservation commit is done on this branch, not pushed. It matches your S00-verified sources and deliberately leaves your S01 edits (config.py, design_intelligence/operators.py, tests/test_di_operators.py), dec11_sprint/, the sprint/roadmap docs and ACTIVE_STATE.md uncommitted in the tree. This session is not editing the authority code and ran no refresh.
S10 lead: in the 19-run scope, runs 20261013T204408Z-screen-6bdcbd (800 designs) and 20261022T223132Z-screen-ad2b6d (110) have no recorded brief key, so `mine_p2` excludes their pairs ("brief sha missing/mismatch", 314142).


## 2026-12-09 - objective/replay.py brief_hash includes the file path (identity defect, reported not fixed)
Found while registering the home two-way brief. `objective/replay.py::Brief.brief_hash()` hashes
`raw`, and `config.load_brief` writes `out["path"] = str(path)` (config.py:436), so the SAME brief
file hashes differently depending on how the caller spelled the path:

    load_brief_context("examples/briefs/home_goal_2026-12-08/home_two_way_80x50_xo900_w500_steady_2026-12-08.yaml").brief_hash()  -> ce69cabf8c99eff4
    load_brief_context(<same, resolved absolute>).brief_hash()                                                                  -> ed9ffa565b27b852

`design/generated.py::brief_hash` and `research/sources.py::brief_hash` both exclude "path"
("same rule as design.generated.brief_hash"), so replay diverges from the documented rule. Anyone
whose score identity includes this hash (study package pins, ledger rows) is path-form sensitive.
Exact change, for the owner of objective/: strip it in replay.py:

    def brief_hash(self) -> str:
        raw = {k: v for k, v in self.raw.items() if k != "path"}
        return _hash({"kind": "brief", "raw": _plain(raw),
                      "name": self.name, "version": self.objective_version})

Not applied here: objective/ is not the Explorer lane and this moves stored score identities, so it
needs the main session's decision and a re-pin check. Repro is the two lines above.

## 2026-12-09 - Two "home" brief identities exist; do not compare their J
The Explorer lane registered examples/briefs/home_goal_2026-12-08/home_two_way_80x50_xo900_w500_steady_2026-12-08.yaml
(H 75-85 from 900 Hz, V 45-55 from 1600 Hz, cov_v_weight 1.0, constancy strict weight 2.0 tolerance
0.0625, band 900-8000, envelope 500x390x300 soft) to match the owner's starting point in
docs/evidence/home_goal_2026-12-08/README.md ("constancy weight 2, tolerance 0.0625, cov_v_weight 1,
so a random 45-55 beam costs about 2.7 J").

The main session's reseed campaign has a separate family
examples/briefs/home_two_way_2026-12-08/home_two_way_80x50_xo900_w500_steady{,_2in}.yaml with
band_lo_hz 350 and constancy tolerance 0.165, which reports a 45/55 jump at ~1.5 J where the
Explorer brief reports 8.0 J. Both cite the same owner words. They are different score identities:
the same stored horn gets a different "home J" under each, and neither may be ranked against the
other (AGENTS.md "J is not comparable across briefs").

No file was changed across lanes. Decision needed from the owner/main session: keep one family
(recommended: the owner's stated 0.0625 ratio, i.e. the home_goal_2026-12-08 file) or keep both and
label every table with its brief path. Until then, Explorer goals point only at the home_goal file.

## 2026-12-10 (code agent, Phase 1.4) - beak_v1 identity: typed refusal beak_v1_identity_drift

D-03 predicates decide it: 201 distinct row knob vectors re-materialise to 200 distinct rebuilt
designs (0 collapsed), so no row parameters are dropped; the only recorded-vs-rebuilt hash-input
difference is params.grid.rows.parent_rows.implementation_sha256 (historical 3ce85c... /
d6fb8c... vs today's accepted 3c0e...). Reproducing the recorded hashes would require rewriting
that wrapper field (a new identity rule), so the cohort is refused and C stays closed. Evidence:
docs/evidence/closeout_2026-12-10/beak_identity.md. Note: 3ce85c... is allow-listed, so that
100-row group's geometry is expected to rebuild byte-identically; only the digest label differs.
An owner decision could later authorise carrying the recorded wrapper block through recipe rebuilds,
but that is not in this plan and changes stored identity semantics.

## 2026-12-10 (code agent, Phase 6) - the four .hf_stage_hunter folders are empty

Measured 19:35 ET: C:/Users/hunte/Hrns/.hf_stage_hunter, _20261114, _20261128_solve and
_20261128_text each hold zero files (Force-checked), last written 2026-12-10 09:23-09:24 ET, i.e.
before the close-out plan was authored. No staging tars exist in the umbrella directory. This pass
deleted, moved and uploaded nothing. The public HF dataset chingadalleva/hornlab-search-data still
holds labs/hunter-4060/{manifest,text,solve,dataset} tars; the manifest tar restored byte-identically
(dataset/MANIFEST.json sha256 96950827...). A full content restore is > 500 MB per tar, so it is an
owner decision: accept the Hub as the backup of record (retiring D-09's empty-staging premise) or
authorise tools/hf_sync.py pull --lab hunter-4060 --into dataset_ext/hunter-4060. Summary:
docs/evidence/closeout_2026-12-10/F_SUMMARY.md.

## 2026-12-11 (Agent S, Phase 4.1-4.5) - placement: non-owned patches and findings

1. **Non-owned patch (tests/system/test_assembly_pose.py): make the real-horn tests CI-visible
   through the vendored fixture.** The two real-geometry tests still gate on
   `_REAL_HORN = ... / "system_runs" / "system" / "ref_case"...` and skip on a clean clone. WP7a
   section 6.1 says existing tests switch their mesh source to the vendored fixture. Exact patch:

   ```diff
   -_REAL_HORN = Path(__file__).resolve().parents[2] / "system_runs" / "system" / "ref_case" / (
   -    "horn_full/lecleach_rollback_1in_v6_9e02db06ecc3/mesh.msh")
   +_REAL_HORN = Path(__file__).resolve().parents[0] / "fixtures" / "placement" / "dedea434" / "mesh.msh"
   ```
   The fixture is the byte-identical dedea434 mesh (sha256 9b4057c2...), already committed by this
   phase. Owner: system-test lane. Not applied here because test_assembly_pose.py is outside the
   Agent S ownership list.

2. **v1 collision defect (recorded, v1 frozen).** `boundarylab/collision.py::_closest_segment_segment`
   returns `p2 + d2 * s` for the second witness instead of `p2 + d2 * t`, so v1's edge-to-edge term
   can overstate a gap (e.g. 3.000 mm reported where the exact gap is 2.725 mm on dedea434 dz=0,
   320x500x360 cabinet). v1 stays byte-identical for replay; v2 (`exact_triangle_box_v2`) computes its
   own edge term with the corrected helper. If a future replay needs the v1 *value* to change, that is a
   new method id, not an edit. Evidence: docs/evidence/placement_frontier_2026-12-10/README.md.

3. **test_runner mapping gap.** `tools/agent/test_runner.py --mapped` has no `system` or `placement`
   target yet (WP7a 7a-7 owns that wiring). Mapping `boundarylab/collision.py` currently falls back to
   the GUI subsystem and `.opencode/oh-my-opencode-slim.json` forces FULL, which is why this phase's
   validation used the focused `tests/system/placement` suite plus `tests/system/test_clearance.py`
   (62 tests) rather than a full run. The live campaign forbids native/BEM tests in this window.

## 2026-12-10 (code agent, gate G1 reconciliation) - parity tool ambiguity gap (latent)

Independent verifier finding F1: tools/geometry/rows_bb_replay_parity.py gives a multi-digest
design the verdict ambiguous_rows_bb_digest WITHOUT a digest key (around lines 153-157) and the
summary skips rows without a digest (around lines 195-199). So summary[digest].ambiguous can never be
non-zero, n excludes ambiguous designs, and the --write-allowlist condition cannot see a digest that
is also carried by a multi-digest design - which would violate D-02's "every design of a digest"
rule in a future population. Today multi_digest_designs = 0, so the d6fb8c 200/200 allowlist entry is
unaffected. Not changed in this pass (the tool already produced committed evidence). Smallest repair
when approved: require _inventory(designs)["multi_digest_designs"] == 0 in the allowlist branch (or
attribute each ambiguous design to each of its digests) plus a two-digest fixture test.

## 2026-12-10 (code agent, Phase 3.2 / D-15) - brief content identity landed additively

`objective/replay.py` now exports `brief_content_hash(brief)` (schema `brief-content-v1`) and
`brief_source_provenance(brief)`. `Brief.content_hash()` is the method form. The payload is the
fully resolved brief (inherited `extends` included) minus loader metadata `path`/`config`; it is
stable under relative vs absolute spelling, a copy at another location, and mapping key order.

Compatibility decision: NO historical identity moved.
- `Brief.brief_hash()` is unchanged and stays the legacy score identity (still path-inclusive;
  pinned `ce69cabf8c99eff4` for the relative home_goal w500 brief in tests).
- `design.generated.brief_hash` and `research.sources.brief_hash` keep their 12-char legacy rule.
- `campaign_size_policy.describe` keeps `resolved_brief_sha256` bit-for-bit (now labelled
  `resolved_brief_sha256_schema: legacy-path-inclusive-v1`) and adds `brief_content_hash`,
  `brief_content_hash_schema`, `brief_source_path`, `brief_source_sha256` beside it.
- `rundir.write_run_provenance` adds `brief_content_hash_schema` plus the source fields. Follow-up
  correction (same day): the payload now extracts `objective.version` from the resolved block, so a
  resolved `Brief` and its raw dict hash identically. New values differ from the first
  day's dict fallback; recorded historical files are untouched and no legacy field was removed.
New cohort/BO/study work should use `brief_content_hash`; no stored score/design/solve/BO identity
was rewritten. Tests: `tests/test_brief_content_identity.py`.

Resume hazard (same day): existing runs/*/provenance.json entries carry the pre-correction fallback
value under brief_content_hash; new entries use the canonical value and add brief_content_hash_schema.
A resumed run mixes both under one key. Historical files are not rewritten; readers must key on the
schema field, not assume one scheme per file.

2026-12-11 CPU workflow acceleration: Explorer regression fixture blocked twice by AttributeError locating discover_tiers for monkeypatch (live.A then explorer.build). Explorer optimization remains unvalidated; do not deploy until fixture is corrected and focused checks pass. No live service was restarted.

## 2026-12-11 - W400 close-out packet, holds and next-agent handoff

Landed: D-15 path-free brief content identity (additive; legacy fields untouched), preflight A/B
identity completeness + malformed-YAML load failures, the W400 geometry packet (9 configs + 3
follow-ons), the W400/W500 successor mapping, and the workflow prompt/skill updates. 180 focused
tests pass; ruff clean; independent verifier PASS. No GPU, mesh, solve or launch.

Owner/integrator holds (full detail in docs/handoffs/W400_CLOSEOUT_HANDOFF_2026-12-11.md):
budget ruling (v2p 160 vs 15-30 trial; 100/100/100 vs 120/120/80; hyb 185/165 vs 150); D-21
W400-J vs W500-F successor identity (do not edit J configs into F in place); V2A hold/isolate;
full-mesh preflight for v2p_broad and crowe_x_expanded; ATH legacy cohort; stale runs/.gpu.lock
pid 39788 (not live, not removed); tracked-vs-scratch W400 brief path. No successor queue YAML was
created (P3-only would duplicate the staged F campaign; W400-J/W500-F would mix identities).

## 2026-12-11 - Freeform-hybrid geometry audit (parent action)

Dossier: docs/research/typologies/freeform_hybrid_portfolio_2026-12-11.md (read-only audit; no code/queue edit).
- Confirmed: n420_d5f6, n400_748a, n420_2964, hyb_ab, hyb_ba are all grid/sculpted_rosse_dir_v2p; crowe_x is osse_rollback; biradial is typology/biradial. The n4xx seeds are 4.6-8.3% normalized distance apart; the compact seeds sit at 0.909/0.992/0.989 of the width upper bound; 11/13 knobs are searched, g_exponent/g_tmax are frozen.
- Defects: finish_start is parsed but never used (a fresh Finish() with zero amplitudes is passed); parent_id FAV-010 is a lineage label, not the immediate parent; Crowe-X is a labelled OS-SE hybrid, not Crowe CAD; biradial is partial Keele (per-plane law, superellipse mouth, our 25 mm throat blend).
- Stop the n4xx/hyb continuation. Keep the first Crowe-X/biradial 120 runs as learning. Ranked next: Home-size osse_rollback; re-bounded Keele biradial; v2p termination/rollback bracket; FAV008 2x2 h_exit/v_entry. No launch, no imported code edit, no running-YAML edit.


## 2026-12-11 - Home-system / compact horn / WCGO research-basis preservation (parent integration requested)
Owner requested durable research memory, including WHY, from the Compact Home, crossover and WCGO handoffs plus Rev5.5/6. New canonical reading entry: docs/research/home_system_synthesis_2026-12-11/README.md. Original crossover handoff copied verbatim from Downloads; independent Rev55 review copied from scratch; 60-horn derived CSV, dashboard and audit output preserved under docs/evidence/home_system_synthesis_2026-12-11/. SHA256 equality verified for all five copies. New scoped claim KH-046_home_crossover_match_vs_spacing_screen.md is UNREVIEWED, not a new design law or score. Existing compact/WCGO/Rev6 handoffs referenced in place. Exact parent-owned catalog/knowledge hub entries, route extensions, source registry rules, review gates and no-rebuild boundary are in docs/research/home_system_synthesis_2026-12-11/REGISTRY_INTEGRATION.md. Please reconcile and apply those in the parent documentation integration; do not re-ingest all sources, duplicate registries or promote source access levels. Shared dirty catalogs/routes not changed by this lane. No Git mutation, solver, code, production objective, queue or cache/index rebuild. Archival source and evidence files are untracked until parent integrates; do not clean them.

## 2026-12-11 (19:30 ET) - Rev 6.2 Lane A: pre-existing failure in tests/test_home_fitness_support.py (owner of that file to decide)

`tests/test_home_fitness_support.py::test_replay_equality_on_all_saved_cohort_responses` fails on
`assert len(_COHORT_RESPONSES) == 127` because the local `runs/` tree now yields 669 matching
`response.npz` paths (the count grew with every campaign since the test was written). It is a
data-count assertion on git-ignored `runs/`, not a replay-equality failure: the replay loop below it
never runs.
Proof it is not caused by the Rev 6 runtime fixes: the identical failure reproduces in the frozen
`hornlab-runtime-rev6a` worktree (git HEAD `0f5c3f3f` code, no lane edits, only the shared `runs/`
junction), `assert 669 == 127`.
Not weakened, not skipped, not edited (file is outside Lane A's write scope). Suggested fix for the
owner: assert the replay equality over the cohort that is present, or pin an explicit file list,
instead of a repository-count constant.

## 2026-12-11 (19:55 ET) - HF speed Lane B: FDTD spike CLOSED, F-0 failed (source/mirror); no GPU run

Lane B (research/hf-speed-2026-12-11 worktree) closed B3/F-0 with the measured reason; B4 GPU
spike was not run (F-0 failed first; Lane A window-1 references absent, GPU held by the home
queue). Full evidence: docs/evidence/hf_speed_2026-12-11/laneB/{cpu_proof/README.md,REPORT.md}.
- The box->unfold->representation chain is exact on a synthetic monopole (-0.04..-0.09 dB level,
  0.03-0.29 dB spread at 3.15-8 kHz), so the failure is the k-Wave source/mirror.
- Full-domain pulsating sphere at PPW 4 (a=20 mm, ka<=3): clean monopole pattern (0.08-1.24 dB
  spread) but level 1.3-3.6 dB below the discrete-flux monopole and +0.2..+6.5 dB above the exact
  pulsating-sphere solution; the 0.5 dB bar is missed under both conventions.
- Quarter-domain mirror case: 132.6 Pa source/slab spike (vs 0.299 Pa full) because smooth_rho0
  bleeds a 1000:1 slab into the on-plane source; two fixes attempted (source-plane air criterion,
  Fortran-row remap), stopped on rule 8. The 0.3 dB mirror bar is not assessable.
- The M1 throat piston only meets the air-density criterion after a 3-5 node axial shift
  (z=5-22 mm), i.e. no longer the settled throat-plane source; wall-density 100x/1000x has
  11.1/109.2 Pa source spikes, so that decision is not assessable either.
- Two adapter silent killers worth remembering for any future FDTD: (1) k-Wave u_mask rows are
  Fortran order (matlab_find flattens order=F), while np.argwhere is C order; (2) smooth_rho0 +
  1000:1 wall + a source at/near the wall injects into high-density nodes.
- Voxelization passes (M1/M4 convex-hull leak check); M1's 3 mm wall is 2.10-3.26x volume at
  PPW 4-8 (sub-cell representation, recorded); M4 at PPW 8 is 1.011 (within 2%). Sensor I/O
  dominates wall time: 335 s for a 19^3 sphere (1,178 points), 848 s for M1 PPW 4 (15,210
  points), and a PPW 6 27^3 sphere did not finish inside a 50-minute cap; F-4 must budget it.
No canonical file changed except this append; no GPU job, queue, lock or cache was touched.
## 2026-12-12  S2  Plan section 3.2 item 5 "extra delay within +/-0.25 ms" has no nominal (measured)

S2 implemented the only neutral default (nominal 0.0, residual -0.25/0/+0.25 ms). The parent
follow-up measured the truncation with `system.speaker_score.delay_sweep`
(docs/evidence/campaign_rev6_2026-12-12/speaker/{delay_sweep.py,delay_sweep.json}; section
"Delay-grid truncation: measured" in S2_readout.md).

Measured (6 cases, both mesh policies and both boxes, at the fc/slope each score selected;
-2.0..+2.0 ms in 0.05 ms steps):
- Truncation penalty (selected edge vs interior minimum) +0.000..+0.504 L_spk. Interior
  minima: FAV-009__10in +0.15 (1.617 vs 1.874), FAV-001__12in +0.90 (2.166 vs 2.255),
  FAV-010__12in +1.35 (3.929 vs 4.433), HOME-B__10in +0.25 (2.210, penalty 0),
  LEAD-420__12in +0.90 (2.371 vs 2.475), 7b8c0a55d1f3__12in +0.85 (2.483 vs 2.621).
- 4/6 optima lie outside +/-0.25 ms; 5/6 are not one of the three pinned samples (the 0.25 ms
  step is also coarse: FAV-009's optimum is +0.15).
- The penalty exceeds the runner-up delta in 4/6 measured cases (FAV-009, FAV-010, LEAD-420,
  7b8c), so the selected fc/slope/delay can change, not only L_spk.
- Joint fc x slope x delay on FAV-001__12in: 800 Hz still wins with delay free (2.166 @ +0.90
  vs 900 Hz 2.197 @ +0.90, gap +0.031), but the fixed-grid median gap in readout (a) was
  +0.136, so the fc margin depends on the delay grid.

Unaffected: curve/EQ/loss definitions, driver normalisation, the >4 kHz splice, the SYS-18
detector, and every existing default score (nominal 0.0 reproduced byte-identically by
tests/test_rev6_speaker_score.py::test_stored_case_json_reproduces_at_default; 13 tests pass
locally).

Would move if a nominal or wider/finer grid is adopted: the selected delay; the selected
fc/slope where the penalty exceeds the runner-up gap; the corresponding L_spk, runner-up
deltas and SYS-18 status at the selected point; and the readout's (a)/(b)/(e) aggregates to the
extent their selected points move. Re-score all 38 with
`score_case(..., delay_centre_ms=..., delay_offsets_ms=...)` before freezing kappa or accepting
S3. The API is additive and defaults to the current behaviour.

Recommendation: state the nominal from the geometric throat-to-cone path difference (the
acoustic phase centre is not measured; it is an assumption) and search at least +/-0.5 ms
around it with steps of at most 0.05 ms; until the nominal is agreed, widen to at least
+/-1.5 ms with the same step. Do not keep the 3-point +/-0.25 ms grid.

## 2026-12-12  Queue pause driver: repo-root resolution and PS 5.1 stderr (parent integrator)

Rule 5 note: I edited two Lane A-owned scripts under
`docs/evidence/campaign_rev6_2026-12-12/queue/`. Exact changes, so Lane A can reconcile or revert:

1. `pause_and_run.ps1` and `smoke_kill_resume.ps1`: `Set-Location (Split-Path (Split-Path (Split-Path
   $PSScriptRoot)))` resolved to `<repo>\docs` because the scripts sit four levels down
   (`docs\evidence\<campaign>\queue`). Every relative path then missed (`runs\nights\...` absent,
   `runs\.gpu.lock` absent, `.venv\Scripts\python.exe` absent, `spk_smoke_10.yaml` absent). Now four
   splits plus a `pyproject.toml` guard that throws instead of waiting silently.
   Evidence: the armed driver started 23:18:20 local with `-WaitMinutes 120` and its log held only the
   first line; `Split-Path`x3 -> `<repo>\docs`; `<repo>\docs\runs` does not exist. After the fix the
   same script with `-WaitMinutes 0` prints `state=running` where it previously could only print
   `state=absent`.
2. `pause_and_run.ps1`: `$ErrorActionPreference = "Stop"` plus `& $py ... 2>&1 | Tee-Object` made the
   first stderr line of the python tool a terminating ErrorRecord, so the session aborted before the
   smoke and before PAUSE was removed - the queue stayed parked. Native calls now run under
   `Continue` with `$LASTEXITCODE` deciding, and the body is wrapped in try/catch/finally so PAUSE is
   always removed, which is what the script header already promised.

Both files parse with 0 errors; neither has been run end to end yet.

## 2026-12-12  STATUS_B.md has two mechanical breaks (Lane B-owned; not edited)

- line 37: `...selection/COMPACT_SEED_CHECK.mdGPU_REQUEST: G3 + G4 READY v1 ...` - a lost newline that
  swallows the GPU_REQUEST header.
- line 198: `+ the 120 queued);` at column 0 inside a paragraph - renders as a stray bullet.
Both are in the uncommitted working copy, so Lane B can fix them in its next write.

## 2026-12-12  Two environment traps that produce false "product failures"

- Bare `python` (system 3.13) fails 10 of the speaker tests: no `meshio`, and a `site-packages\tools`
  package shadows this repo's `tools` namespace (`ModuleNotFoundError: tools.analysis`). The same files
  pass 71/71 in `.venv`. Any validation report must name the interpreter.
- `tools/analysis/rev6_bo_follow.py --time-fit` can only run in `../oc-wt/bo-study/bayes-venv`: `.venv`
  has torch 2.14.1+cpu but no botorch/gpytorch. That venv is outside the canonical checkout, so the
  4b BO PASS is not reproducible from this tree if it is cleaned up.

## 2026-12-12  Parity/smoke shutdown swept every lane (addendum to the queue-script entry above)

`speaker_solve_parity.py` calls `worker.shutdown()` with no lane pinned. With
`HORNLAB_BEAT_WORKER_DIR` unset, `lane_from_env()` returns None and `worker.shutdown` falls back to
its documented "historical all-hosts" behaviour (`hornlab_search/solve/worker.py:549-563`), so a
parity run beside a live queue considers every BEAT host on the machine and force-kills survivors.
Observed on the FAV-001 v2 run at 00:38: the tool logged `worker shutdown warning: BEAT host
process(es) still alive after release: [33544, 34024, 34804, 37840]` and force-killed a tree in the
same function. Those four pids are the live `hornlab-runtime-rev6b` queue chain (runner venv, runner
interpreter, launch_rev6.ps1, its conhost); they survived, and the parity result itself is unaffected
(all_pass=True). Fix applied to both queue scripts: `HORNLAB_BEAT_WORKER_DIR` is now pinned to
`<repo>\runs\lanes\gpu\workers` next to `HORNLAB_GPU_LOCK`, matching what the queue's own jobs set.

## 2026-12-12 01:05 ET (integrator sweep) - exact corrections requested for Lane A STATUS_A

Independent audit (2026-12-12 ~00:20 ET) vs disk, for Lane A to apply in STATUS_A (integrator did not edit lane-owned file per rule 5):
1. rev6c pin: STATUS_A claimed `50fcbcce`; `git -C hornlab-runtime-rev6c rev-parse --short HEAD` returned `7ec2ef91`, and `g4_v2p_wall_seed.yaml` does not exist at `50fcbcce`. Re-pin to the true hash and re-run the CPU-only night dry-run at that hash before chain hand-over.
2. STATUS_A header timestamp "2026-12-12 22:45 ET" was ~23 h in the future at audit time; correct to the actual write time.
3. Record the osse_rollback revalidation (Lane B): preflight re-run after hi 215->220 edit, and an explicit seed==hi decision.
4. Record the parity exit-code gate defect (exit 0 on all_pass=False) as an S-lane open with the thresholds untouched.
Pause-driver cwd/stderr defects were fixed by the owning lane and relaunched ~00:33 ET; no integrator relaunch was made.

## 2026-12-12  S1 parity v2 landed (both cases PASS) and the S3 smoke found a scorer/fitness mismatch

Parity, run at the stored full-solve frequencies with `_require_same_grid` (canonical repo, `.venv`,
`HORNLAB_GPU_LOCK=refuse`, lane pinned):

| case | policy | half dofs | half solve | dL_spk | on-axis | RMS60 | beamwidth | all_pass |
|---|---|---:|---:|---:|---:|---:|---:|---|
| FAV-001__12in | EPW 6 | 8245 | 214.8 s | -8.17e-06 | 0.00016 dB | 0.00055 dB | 0.0021 deg | True |
| LEAD-500__12in | EPW 8 | 8017 | 189.9 s | -5.56e-05 | 0.009 dB | 0.013 dB | 0.170 deg | True |

Both full rebuild shas match the stored meshes (cd0c0867ef594ee8 / 2eb5f2e6f447183c); half mesh free
edges all on x=0, non-manifold 0 for both. Summaries: `speaker/parity/{FAV-001,LEAD-500}__12in.json`;
console capture in `queue/parity/*.v2.out`. The v1 `all_pass=false` does not reproduce on either
policy, which supports the review's "comparison artefact, not physics" hypothesis. Lane B still owns
the S1 verdict in `science/S1_S2_S3_REVIEW.md`.

Smoke (S3, `queue/smoke_kill_resume.ps1`, 12in box, `speaker_v1`, budget 10): kill/resume mechanics
worked - killed at rows=2, 0 partial field files, resume continued to 8 rows, 9 speaker cases on
disk, total wall 1346.9 s. **But every candidate went unscored**:

    speaker score failed for <hash>: solver_meta.angle_convention does not declare the H/V planes

cause: the in-loop `case.json` written by `_solve_and_store` had no `solver_meta` at all (status
"solved", fields.present, `solver_meta` key absent), and `speaker_score.py:848-850` refuses a case
without the H/V planes. Resume exited 1; `speaker_cache` hit/miss both 0.

**That tree moved under the measurement.** `hornlab_search/search/speaker_fitness.py` was modified at
00:51:35 local, mid-smoke, adding exactly the `solver_meta` persistence and a cache guard that
invalidates entries lacking it (uncommitted, +25/-6). The resume process imported the module at
00:47:56, before the edit, so the whole smoke ran pre-fix code. The smoke is therefore not S3
evidence as it stands: it must be re-run on a frozen tree (GPU is busy with cl3_a6b3, so at the next
pause). A live edit to an imported module during a measurement is a rule violation in its own right.

Also broken in that script: `Start-Process -RedirectStandardOutput $env:TEMP\rev6_smoke_resume.out`
produced a 0-byte file on both runs, so the exit-1 reason is not in the evidence; the row counts come
from `search.ndjson` only.

## 2026-12-13  rev6-s3  S3 replay: a GPU-lock refusal is scored as a design row (classification proposal)

What I was doing: fixing the S3 replay proof so a fresh-dir replay can be trusted evidence (see
`docs/evidence/campaign_rev6_2026-12-12/speaker/S3_REPLAY_ROOT_CAUSE_2026-12-13.md`).

What happened (exact artifact): replay run
`runs/smoke_speaker_v1c_replay/20261212T171750Z-screen-b62d67` carries one row with
`"speaker_status": "installed_solve_failed"`, `"speaker_value": 1000.0` and

    "speaker_reason": "GpuBusyError('GPU busy: hunte running \"hornlab-search search --config
    examples/typologies/campaign_rev6_2026-12-12/g4/g4_v2p_wall_seed.yaml --budget 260 --mode screen\"
    (pid 29604) since 2026-12-12T12:02:10')"

plus `"stop_reason": "strict_uneligible_seed"` and `budget_counts.valid = 0, speaker_invalid = 1`. A
busy GPU (another lane's live solve) became a design verdict on the seed.

What I tried: (a) found and fixed the trigger - `speaker_fitness._solve_and_store` called
`speaker_solve.solve_installed` without `runs_root`, so the in-loop solve locked `<repo>/runs` while
its owning `search --runs-dir runs/<x>` held `runs/<x>/.gpu.lock`; it now passes
`_runs_root_of(run_dir) = Path(run_dir).parent` and nests (test:
`tests/test_rev6_speaker_fitness.py::test_the_in_loop_solve_takes_the_runs_root_of_its_own_search`).
(b) stopped short of the classification change: `outcomes.classify` maps every non-solved
`speaker_v1` row to `CATEGORY_SPEAKER` (`speaker_invalid`, `kind="speaker_refused"`), and `evaluate()`
documents "NEVER raises (except MeshConsistencyError)". Both are existing contracts, so I did not
change them.

What I need decided: should a GPU-lock / backend-availability failure in the in-loop speaker solve be
an infrastructure event rather than a design refusal - i.e. `CATEGORY_TRANSIENT` (strict seed ->
`strict_infrastructure`, generation -> `retry_same_candidate`) instead of `CATEGORY_SPEAKER`, and/or a
typed `GpuBusyError` that `evaluate()` lets out (amending the "never raises" contract)? Either changes
`budget_counts.speaker_invalid` accounting and `SpeakerUnhealthyError` streaks, so it needs an owner
ruling before implementation. Evidence chain, code cites and the smoke/night tooling are in the note
above; the second, independent S3 question (a fresh-dir replay cannot produce `speaker_cache: "hit"`
because the speaker case cache is per run) is written up there too.

## 2026-12-13  rev6-s3b  S3 replay: cross-run speaker case cache landed (closes the second question)

What I was doing: making B's `--replay` criterion satisfiable without amending it - a fresh-dir
replay must return every first-run design with `speaker_cache: "hit"` and identical
`speaker_solve_seconds`.

What happened before (exact code fact): `speaker_fitness.speaker_case_dir(run_dir, hash)` stored the
installed case under `<run_dir>/speaker/<hash>`, so a fresh run dir could never hit and
`smoke_check.py --replay` could only report `RE-SOLVED`. The selftest had passed only because it
synthesises a replay dir that already contains case dirs.

What I did (owner decision: keep the criterion, build the cache): the case root is now
`<cache-dir>/speaker_cases/<identity>/<design_hash>/`, identity = 16-hex digest of (cache schema,
score id, installed grid id, box, model); `EvalContext.cache_dir` is threaded through evaluate;
`_cache_is_current` remains the sole authority (stale or wrong-identity records re-solve, a dir
without a current `score.json` is a miss); storage is still atomic; `smoke_check.py`'s kill/resume
snapshot now resolves case dirs from the rows' `speaker_case_dir` (old per-run glob kept as a
fallback); the v1d chain passes `--replay` again and bounds the replay with `--max-evals <main rows>`
(cache hits never spend `--budget`, so the replay would otherwise draw past the proof and spend real
solves). Tests: two run dirs share one case cache (one solve call, second row `hit`, same seconds),
box/model/score_id/grid_id each re-solve exactly once, the case dir's last component is the design
hash, and evaluate passes `ctx.cache_dir`. Note: `docs/evidence/campaign_rev6_2026-12-12/speaker/
S3_REPLAY_ROOT_CAUSE_2026-12-13.md`, "Resolution".

What I need decided: nothing for the replay criterion (closed). The earlier block's other item
still stands: should a GPU-lock/backend-availability failure in the in-loop speaker solve classify
as `CATEGORY_TRANSIENT` rather than `CATEGORY_SPEAKER`? Fix A removed the trigger; the
classification gap is unchanged and still needs an owner ruling.

---

## 2026-12-14 17:15 - CONCURRENT WRITE COLLISION in hornlab_search/search/speaker_fitness.py (installed integration lead -> Campaign S / cache owner)

**What happened.** The installed-system integration lane added the installed-pose discriminant to
`speaker_identity` / `speaker_case_dir` / `_cache_is_current` / `verified_cache_request` /
`speaker_terms_for` / `_solve_and_store` between 16:50 and 17:05. The cache owner's bounded
driver-exit correction landed in the SAME functions at 17:06:49 (new `PHYSICAL_IDENTITY_SCHEMA`,
`resolved_physical_inputs`, `physical_identity_digest`, `CACHE_SCHEMA` v3 + `LEGACY_CACHE_SCHEMA`
v2, `_cache_is_current(..., expected_physical, expected_physical_identity, legacy)`). The two edits
are now interleaved in one file.

**Good news, verified by inspection at the new bytes:** the cache owner's version KEEPS the pose
channel — `_identity_payload(box, model, pose_offset_mm=None, physical_identity=None)`,
`speaker_case_dir(..., pose_offset_mm=..., physical_identity=...)`,
`_cache_is_current(..., pose_offset_mm=...)`. Pose separation still holds:
`speaker_identity("12in","full")` (nominal, key omitted) = `902290c684b8bb6d`;
`speaker_identity("12in","full", pose_offset_mm=(0,-17,271.127))` = `c8aaff4253fda712`;
explicit zeros give the nominal hash. So the two discriminants compose rather than conflict, and no
stored record changes identity at the nominal placement.

**Defect in the new bytes (cache owner's to fix, not edited here).** 26 of 53 tests in
`tests/test_rev6_speaker_fitness.py` fail with
`assert 'physical_identity_invalid' == 'verified_cache_blocked'`.
Cause: `speaker_terms_for` resolves `resolved_physical_inputs(...)` at :1273 and returns
`speaker_status="physical_identity_invalid"` on failure BEFORE the `verified_cache` guard is
evaluated at :1294. Every guard test constructs a synthetic design that cannot resolve a full
physical identity, so the guard's own blocker token is never reached. Suggested direction (owner's
call): evaluate the guard first when `verified_cache is not None`, so a malformed/absent/changed
guard reports its own `VERIFIED_CACHE_*` token, and resolve the physical identity only on the
authorised path. Do not relax the guard tests to accept `physical_identity_invalid`.

**Exact failing node IDs** (production .venv, `-m "not slow and not gpu and not crosscheck and not native"`,
all in `tests/test_rev6_speaker_fitness.py`):
`test_verified_cache_legacy_case_without_a_binding_is_a_miss_not_a_reuse`,
`test_verified_cache_blocks_a_replay_miss`,
`test_verified_cache_blocks_a_replay_of_an_unbound_case`,
`test_verified_cache_blocks_stale_evidence`,
`test_verified_cache_blocks_a_malformed_guard`,
`test_verified_cache_blocks_an_unauthorized_request`,
`test_verified_cache_blocks_a_changed_request`,
`test_verified_cache_blocks_an_unverified_case`,
`test_verified_cache_blocks_a_changed_physical_declaration`,
`test_verified_cache_blocks_on_a_broken_guard_instead_of_raising`,
`test_frozen_v2_scoring_is_unaffected_by_the_guard`, plus 15 more in the same module
(26 failed, 27 passed).

**Independent of the collision, green:** 87 passed across
`tests/test_rev6_speaker_solve.py`, `tests/test_driver_exit_cache_identity.py`,
`tests/system/test_alignment_study.py`, `tests/system/test_freestanding_e2e.py`,
`tests/system/test_stage_plan.py`, `tests/system/test_preview_identity.py`,
`tests/system/test_stage_packet_verification.py`.

**What I need decided:** who finishes the guard ordering above. It is Campaign S's file under the
readiness-plan ownership table; this lane will not edit that region.

### 2026-12-14 17:40 - the collision above is CLOSED (same lane, resolution note; the block above is kept verbatim as the record of what was seen)

The cache owner finished the verified-cache guard ordering before the evidence doc was finalised.
At the settled bytes:

    .venv\Scripts\python.exe -B -m pytest -o addopts="" -p no:cacheprovider -q --tb=no ^
      -m "not slow and not gpu and not crosscheck and not native" tests/test_rev6_speaker_fitness.py
    61 passed in 37.52s

and the joint run over the pose/session, support-gate, solver, fitness, exit-identity, stage,
preview, placement and discovery modules:

    301 passed, 7 deselected in 88.16s (0:01:28)

So both discriminants now live together in `search/speaker_fitness.py` with no failing node:
`pose_offset_mm` (this lane) and `physical_identity` (cache owner). The nominal placement still adds
no key to the identity payload, so no stored record changes identity; a non-nominal pose changes both
the case directory and the verified request. No further decision is needed on the guard ordering.

### 2026-12-16 - component-preview audit follow-ups (read-only findings; parent did not edit other lanes' files)

1. hornlab_search/system/installed_session.py:859-862 still emits a note saying stored installed
   fields use exp(+iwt). lignment_study.propagation_sign_check on installed cases fits
   exp(-iwt) (9-10 deg error vs 121-137 deg for the opposite convention) and
   installed_replay.prepare_case conjugates once. Someone owning that file should retire or
   correct the note (parent left the file untouched).
2. Root LICENSE file is absent while pyproject.toml and README.md declare
   AGPL-3.0-or-later. Owner/legal should add the AGPLv3 text before distribution. Attribution
   and compatibility facts are recorded in docs/evidence/component_assembly_2026-12-16/README.md.
3. New CPU component-preview engine, GUI panel, CLI and paired validation are additive in
   system/component_assembly.py, gui/data_installed_preview.py, gui/static/hw_installed_preview.js
   and system/cli.py; no solver/objective/score identity changed.

### 2026-12-16 - phase-contract note and root license resolution (closeout)

1. Verified the installed producer convention again: lignment_study.propagation_sign_check
   on stored installed cases fits exp(-i omega t) (9-10 deg median error vs 121-137 deg for
   exp(+i omega t)); installed_replay.prepare_case conjugates once. The conditional note in
   installed_session.py was clarified to describe only the counter-observation case rather
   than implying the normal case contradicts the producer.
2. Root LICENSE now carries the unmodified official GNU AGPLv3 text (34,523 bytes; SHA-256
    D96A4FF68AD6D4B6F1F30F713B18D5184912BA8DD389F86AA7710DB079ABCB0), matching the existing
   AGPL-3.0-or-later declaration in pyproject.toml/README.md. GPLv3 upstream notices and
   source obligations for Boundary Lab / BEAT-derived files remain unchanged; this is not a
   relicensing of GPL-covered upstream parts and is not legal advice.

### 2026-12-22 - QD GUI integration map recorded (docs only)

1. Filed docs/handoffs/qd_gui_integration_2026-12-17/03_EXISTING_GUI_MAP_2026-12-22.md: factual map of CMA-ME GUI connectors, Explorer/DI layout and workflows, explore->select->improve exits, QD v2 shapes/semantics, reusable seams and open design decisions. The previously untracked packet (00_RUNBOOK/01_DESIGN/02_BRIEFS/verify_steps.json) is tracked in the same commit.
2. Routing updated in the same commit: CONTINUITY, ISSUES (open QD-GUI decisions), INDEX, CODE_MAP, ACTIVE_STATE, START_HERE. No code, GPU, queue or objective change; QD v2 GUI implementation remains unbuilt and the priced verification proposal remains NOT AUTHORIZED.
3. Senior-agent entry for any QD GUI work: the map first, then 01_DESIGN.md/00_RUNBOOK.md in the same folder. Watch the named hazards: generation-less compare-tray keys, gen-dropping #/hw/quick?horn=, and QD rows carrying no score_id (join identity from snapshot/replay, never pool contexts).

### 2026-12-24 - throat-load swing, and a design check that reported "not seen" without looking

1. `design_intelligence/diagnose.py::_rule_ripple` returned "not observed" for sweeps whose points are too far apart to show a
   ripple. Rule R-RIPPLE needs points at most 1/10 octave apart; 539 of 64,891 archived solves have that. It now reports only the
   points it could test, or "unsupported" with `grid_too_coarse_for_ripple` and the point spacing. `tests/test_di_diagnose.py`
   held one test that expected the old answer; it was replaced, not loosened. `RULEBOOK_VERSION` is unchanged: the rule text
   always asked for this, only the code did not. The clarification in 02_SCIENCE_RULEBOOK.md is dated.
2. `explorer/query.py::_relaxations` ignored a limit of 0 when naming what blocks a search, because `0 == False`.
3. New report-only number, `metrics/throat_swing.py`. No objective reads it and no gate uses it. Archive numbers, sources and three
   decisions for the owner: docs/research/THROAT_RESONANCE_2026-12-24.md. Decision 2 (a soft term under a new score name) needs
   an A/B on the GPU and the owner's approval; nothing of it is in the code.
4. `tools/analysis/throat_swing_report.py` borrows `load_match.py` from the 2026-12-14 evidence folder for the experimental loading
   cost L. If that script is promoted into the package, point the tool at the promoted version.

### 2026-12-31 - owner rule against the tucked woofer, and the older rules it touches

1. New owner rule in `AGENTS.md`: the woofer is never tucked under the horn's lip. It wins over the one-surface amendment in pull request 95
   (250 mm spacing with the lower lip cut, crossover about 825 Hz). Whoever merges that request should mark those lines as replaced.
2. The spacing rule of 2026-12-15 (shortest spacing first, overhang allowed) was written for 900 to 1000 Hz. It stays, but is no reason to tuck.
3. Left open on purpose: the amendment of 2026-12-14 lets a separate horn overlap the cone in front view. The owner has been asked whether the
   new rule covers that too. Until then ask before proposing one.
4. Answered the same day: yes, the rule covers it. The horn's mouth stays level with the woofer. This wins over the 2026-12-14 amendment.

## 2026-12-29 - Adjoint gradients do not need solver changes for rigid walls

1. `00_ORCHESTRATOR.md` ("Differentiable BEM / adjoint: requires modifying BEAT") and `12_RESEARCH_BASIS.md` (Method D) now carry a dated
   correction. For rigid walls the gradient needs two wall pressures, which `surface_traces` already returns. Claim KH-052, evidence in
   docs/evidence/field_first_2026-12-29. No contract, scoring or code change.
2. Still for the owner: a project module for the wall map. Nothing of it is in `hornlab_search/`; the scratch scripts hold their own
   assembly code and must not be copied in (hard rule 2).
