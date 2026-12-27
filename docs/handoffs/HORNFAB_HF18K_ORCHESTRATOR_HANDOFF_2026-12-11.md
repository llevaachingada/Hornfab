# HF18K orchestrator handoff — runbook, rulebook and agent briefs

> **Replaced, do not follow.** By the two HF speed lanes. Status checked 2026-12-26: [register](README.md).

> **Superseded for execution (2026-12-11 PM)** by the two lane handoffs
> [`HF_SPEED_LANE_A_ORCHESTRATOR_2026-12-11.md`](HF_SPEED_LANE_A_ORCHESTRATOR_2026-12-11.md) and
> [`HF_SPEED_LANE_B_ORCHESTRATOR_2026-12-11.md`](HF_SPEED_LANE_B_ORCHESTRATOR_2026-12-11.md).
> Keep this file as the reference for gate tables and command shapes only.

2026-12-11 ET · Executes [`docs/plan/HORNFAB_HF18K_ACCELERATION_PLAN_2026-12-11.md`](../plan/HORNFAB_HF18K_ACCELERATION_PLAN_2026-12-11.md)
("the plan"). The plan decides everything; this file tells you what to run, in what order, and
what to do when a gate passes or fails. **If something here seems to need a new engineering
decision, it is a gap: append it to `NOTES_FOR_SENIOR.md` and stop that line (hard rule 8).**

## 0. Before anything (every session)

```powershell
.venv\Scripts\python.exe tools/night_status.py --since-hours 48
git log --oneline -3; git status --porcelain
```

- Expect HEAD at or after `c5160e14` on `task/closeout-scorer-queue-2026-12-10`. A newer HEAD
  is fine; a different branch → stop and ask the owner.
- Read `docs/ACTIVE_STATE.md`. If a night is LIVE: **no GPU, no `gpu-clean`, no lock or queue
  edits, no edits to any file imported by `hornlab_search`** (new files are allowed only where a
  WP below lists them). Never pause a live campaign for this program.
- Check which owner decisions exist (§8 of the plan): look for the owner's words in the current
  conversation or a dated AGENTS.md amendment. Never infer approval from a document.

CPU guard (check before any CPU block; defer if it fails):
free RAM ≥ 8 GiB, sustained CPU < 70 %, no paging/thermal distress, ≤ 2 extra workers. Set:

```powershell
$env:OMP_NUM_THREADS="1"; $env:OPENBLAS_NUM_THREADS="1"; $env:MKL_NUM_THREADS="1"; $env:NUMEXPR_NUM_THREADS="1"; $env:VECLIB_MAXIMUM_THREADS="1"
```

## 1. Rulebook (binding for every agent)

1. Edit only the files in your brief. Need another file → `NOTES_FOR_SENIOR.md`, stop.
2. Only the parent integrator runs git. No commits or pushes without the owner's go.
3. Interpreter `.venv\Scripts\python.exe` only. No installs, no `.venv` edits, no fork edits
   (WP-11 branches excepted, on trigger).
4. Never loosen a tolerance, skip a test or widen an assertion. A gate threshold in the plan is
   final; you report against it, never adjust it.
5. Never delete, move or rewrite a run dir, cache entry, record or lock.
6. Paste real terminal output (the pytest count line, `RESULT` lines) into every report.
7. Label every number `[measured]` or `[inferred]`. HF numbers above ~11.6 kHz say "ideal source".
8. Use the plan's names exactly: `hf18k_ext_v1`, `hf18k_audit_v1`, `hf_report_v1`,
   `home_w1_hf_v1`, fidelity labels of plan §4.1, statuses of plan §4.3.

## 2. Sequence and gates

```
O-0 ─┬─ WP-0 (orchestrator) ─┬─ WP-5 E0 (CPU, after WP-2) ── G-E0
     ├─ WP-1 (H-A) ──────────┤
     ├─ WP-2 (H-B) → WP-3 (H-B)        G-0 (all offline tests + H-C review)
     └─ WP-4 (H-C)
queue finished/released + O-1 ── WP-6A → 6M(+6T,O1,O2) → 6D ; WP-6X on CPU ── G-V ── WP-7 ── WP-8 ── G-B
G-B pass + O-2 + O-3 + queue idle ── WP-9 ── O-5 ── WP-10 pilot ── (escalate?) ── G-C
Triggers only: WP-11a (O-6) · 11b (T-N1/T-N2 + O-4) · 11c (WP-4 ≥ 30 %) · 11d (LU > 35 %) · 11e
Addendum (plan §13): WP-R rides inside WP-6M and WP-8 ── G-R · WP-S1 inside the O-1 window ── G-S
                     O-7 + G-R done ── WP-F (H-D) ── G-F · passing rough fidelity ── WP-10 arm C
```

Parallelism: WP-1, WP-2, WP-4 start together (three writers). WP-3 starts when H-B finishes
WP-2. WP-0 and WP-5 are run by you, not an agent. GPU blocks are strictly serial.

| Gate | Pass | Fail |
|---|---|---|
| G-0 | all focused commands below: 0 failed, 0 skipped; H-C review "no blocking findings" | one fix round; second failure on the same error → `NOTES_FOR_SENIOR.md`, stop that WP |
| G-E0 | write the E0 table; apply rule E0 (plan §5.5) mechanically | — |
| G-V | plan §5.6 rules produce `EPW_A`, `EPW_B`, `EPW_REF`, O1/O2 outcomes, 6X pass, 6D rule | apply the stated fallback (`hf12k7_ext_v1`, T-N2, stop at report-only); never invent a third option |
| G-B | any of the three plan §6 conditions | HF = verification only; cancel WP-9/10; report |
| G-C | plan §5.10 adopt rule | keep `home_w1_v1` + mandatory top-10 audit |
| S-1..S-4 | — | actions in plan §6 |

## 3. Your own steps (orchestrator)

**WP-0 (today, read-only).** Create `scratch/hf18k_2026-12-11/WP0/`. Resolve cohorts C-M and C-B
by the plan §5.0 rules. Record each design's run dir, family, `quadrants`, legacy frequency list
(note whether 8000.0 is present), `n_dof`, EPW, `rear_res_factor`, `angle_count`, balloon points,
stored `home_w1_v1` terms and the legacy `lib_shas`. Read `design.json`, `mesh_meta.json`,
`status.json`, `metrics.json` in each design dir and the run's `config.yaml`. Write
`cohort.json` plus `WP0_README.md` (sources, rules applied, every substitution). Any design
whose legacy `lib_shas` beat-bem ≠ `38e5b1f8…` is kept but marked `legacy_pin_mismatch` (it stays
in the audit; its legacy band is still read, not re-solved).

**WP-5 E0 (after WP-2 passes G-0; CPU guard).**

```powershell
.venv\Scripts\python.exe tools/hf/hf_band_audit.py --cohort scratch/hf18k_2026-12-11/WP0/cohort.json --profile ext --epw-a 6 --epw-b 6 --dry-run --out scratch/hf18k_2026-12-11/E0/epw6
.venv\Scripts\python.exe tools/hf/hf_band_audit.py --cohort scratch/hf18k_2026-12-11/WP0/cohort.json --profile ext --epw-a 8 --epw-b 7 --dry-run --out scratch/hf18k_2026-12-11/E0/epw8_7
.venv\Scripts\python.exe tools/hf/hf_band_audit.py --cohort scratch/hf18k_2026-12-11/WP0/cohort.json --profile ext --epw-a 10 --epw-b 8 --dry-run --out scratch/hf18k_2026-12-11/E0/epw10_8
```

Tabulate band DOF, mesh seconds, refusals and k·h_max per design; apply rule E0.

**GPU window (after O-1, queue finished or released by its owner, lock free).** For each job:
follow the `hornlab-gpu-job` skill (gpu-clean, baseline, memwatch with WDDM shared usage,
`$env:HORNLAB_GPU_LOCK="refuse"`, one job, verified shutdown). Evidence goes to
`docs/evidence/hf18k_validation_<YYYY-MM-DD>/` via the `hornlab-evidence` skill. Job list
(H-B prepares exact commands from the tool's `--help`; you run them in this order):

1. 6A: `hornlab-search selftest --analytic` (plus `--freq-max-hz` only if H-B had to add it).
2. 6M band A: C-M × EPW {6, 8, 10} × {8000, 10079.37, 12699.21}.
3. 6M band B: C-M × EPW {6, 7, 8 (+9 if it fits)} × {14254.38, 17959.39} (+ rear 2.0 arm if rule E0 fired).
4. O1/O2: M1 band B at the `EPW_B` candidate with `--angle-count 181`, then `--balloon-points 4096`.
5. 6D: `--profile audit --epw-ref EPW_REF` on M1, M2, M4.
5a. WP-R: the same C-M ladder at EPW 3 and 4 for bands A and B, plus the ≤ 8 kHz band re-meshed at
    EPW 3 and 4 (`mesh_acoustic_ab.py --f-max-hz 8000`, arms `1.5:0.5` and `1.5:0.375` on the
    EPW-8 base). Then `tools/bench/throughput_matrix.py --batch-sizes 1,4,12` on one EPW-4 mesh
    per band.
5b. WP-S1: `tools/bench/beat_quadrature_bench.py` on the C-M band meshes, orders 1, 2, 4.
6. 6X (CPU, quiet machine, free RAM ≥ 16 GiB, not during a GPU job's mesh phase):
   `--backend bempp_cpu` on the three meshes of plan §5.6.

Stop at the cap of each block (plan §7); S-1..S-4 apply. H-C computes the gate tables from the
evidence bytes. You apply the rules, then dispatch WP-7.

**WP-8 → G-B.** After WP-7 lands (integrator commit on the owner's go):

```powershell
.venv\Scripts\python.exe tools/hf/hf_band_audit.py --cohort scratch/hf18k_2026-12-11/WP0/cohort.json --profile ext --out docs/evidence/hf18k_leader_audit_<YYYY-MM-DD>/ext
```

Then `--profile audit` on the top 5 by draft `F_hf` and on every material-failure design.
Then the rough pass on the same cohort (`--epw-a 4 --epw-b 4` plus the EPW-4 low band) and the
Gate R table (plan §13.2).
Write the G-B table (top-20: `fit_w1_v1`, draft `F_hf`, ranks, material-failure flags,
Spearman). Render the top-5 cards with `hornlab-render` (full-band H/V maps). Report the G-B
verdict to the owner in one paragraph plus the table.

**WP-10 (after WP-9 + O-5).** Build the two arm configs per plan §5.10 (config selection rule,
sigma sweep with `tools/search_preflight.py`, size policy check with
`.venv/Scripts/python.exe -m hornlab_search.search.campaign_size_policy --config PATH`, BO
geometry preflight where applicable). Queue them with the `hornlab-night-queue` skill. After
the night: `hf_audit` arm A's top 5, compute the G-C table, run
`tools/hf/lazy_count.py --run <arm B run>`.

**WP-F (only after O-7 and G-R).** Dispatch H-D. Run its F-1..F-4 matrix in a GPU window with
the same hygiene; H-C computes the gates from the evidence bytes.

## 4. Agent briefs

### H-A — `horn-optimization` (WP-1, later WP-7 and WP-9)

> Read plan §4.2–4.4, §5.1, §5.7, §5.9 and the rulebook in this handoff. WP-1 (now): create
> `hornlab_search/search/hf_profiles.py`, `hornlab_search/metrics/hf_report.py`,
> `tests/test_hf_profiles.py`, `tests/test_hf_report.py` exactly as specified. Reuse
> `metrics.home_measurement.measure_home`/`measure_plane` and its `bin_widths_deg`,
> `bin_weights`, `bin_statuses`, `bin_lower_bounds_deg`; write no beamwidth kernel. Public
> interface H-B codes against: `hf_report.compute(legacy_resp, hf_resp, profile) -> dict` and
> `hf_profiles.hf18k_ext_draft(epw_a, epw_b)`, `hf18k_audit_draft(epw_ref)`. Do not edit any
> existing module. Run (BLAS caps set):
> `.venv\Scripts\python.exe -m pytest tests/test_hf_profiles.py tests/test_hf_report.py tests/test_home_fitness.py tests/test_home_fitness_support.py -p no:cacheprovider -q`
> Report: files, the pytest count line, anything you could not do.
> WP-7 (only when dispatched): write the frozen constants from the evidence file named in the
> dispatch; pin them in the test. WP-9 (only when dispatched, queue idle, O-2/O-3 recorded):
> plan §5.9, touching `config.py` and `evaluate.py` only at the named seams.

### H-B — `horn-acoustics` + tools (WP-2, then WP-3; runs GPU commands prepared for the orchestrator)

> Read plan §4.2, §4.5, §5.2, §5.3, §5.6 and the rulebook. WP-2 (now): create
> `hornlab_search/search/hf_extension.py`, `tools/hf/__init__.py`, `tools/hf/hf_band_audit.py`,
> `tests/test_hf_extension.py`, `tests/test_tools_hf_band_audit.py`. Build band specs with
> `dataclasses.replace(config.mesh_spec(mode, cfg), epw=..., f_max_hz=...)` and
> `dataclasses.replace(config.solve_spec(mode, cfg), freqs_hz=...)`. Mirror the cache
> lookup/store pattern of `search/evaluate.py::_compute_band_split` (lines ~1337–1440) and the
> design reconstruction of `cli.py::_verify_body` (~line 1052). Never edit those files. Fake
> backend tests modelled on `tests/test_search_band_seam.py`. Until H-A lands
> `hf_report.compute`, call it through the documented interface; integration order is H-A
> then H-B. Run:
> `.venv\Scripts\python.exe -m pytest tests/test_hf_extension.py tests/test_tools_hf_band_audit.py tests/test_search_band_seam.py tests/test_search_evaluate.py tests/test_solve_cache_namespace.py -p no:cacheprovider -q`
> WP-3: add `--f-max-hz` to `tools/analysis/mesh_policy_ab.py` and
> `tools/analysis/mesh_acoustic_ab.py` (default None, byte-identical behaviour); extend
> `tests/test_mesh_policy_ab.py`, add `tests/test_mesh_acoustic_ab_fmax.py`; run both.
> For the GPU window: produce the exact command list for 6A–6D from your tool's `--help` into
> `scratch/hf18k_2026-12-11/GPU_COMMANDS.md`; do not run GPU jobs yourself unless the
> orchestrator dispatches you inside the window.

### H-C — `horn-verifier` (WP-4 writer; read-only reviewer otherwise)

> Read plan §4.3–4.5, §5.4, §5.6, §6 and the rulebook. WP-4 (now): create
> `tools/hf/lazy_count.py` and `tests/test_hf_lazy_count.py` per plan §5.4. Use pycma's
> `popsize // 2` for μ, read from the run's recorded popsize. Run
> `.venv\Scripts\python.exe -m pytest tests/test_hf_lazy_count.py -p no:cacheprovider -q`.
> Review (read-only) H-A and H-B diffs before G-0: physical conventions (frequency lists,
> band tops, EPW, quadrants, seam frequency on the correct mesh), statuses never silently
> zero, no edit outside the briefs, tests assert behaviour not implementation. After each GPU
> block compute the gate tables from the evidence bytes (not from summaries) and state
> pass/fail per plan rule. You never change a threshold.

### H-B addendum — WP-S1 bench (after WP-3, offline code now, GPU run later)

> Create `tools/bench/beat_quadrature_bench.py` and `tests/test_bench_beat_quadrature.py`.
> Load a saved `.msh` and build the library config through the production seam
> `hornlab_search.solve.beat.BeatBackend.make_config(mesh, spec)` (beat.py ~line 703, returns
> `hornlab_beat_bem.SolveConfig`). Then vary only `quadrature_order` ∈ {1, 2, 4} with
> `dataclasses.replace` (or the config's own copy method) on that returned object, and call the
> library solve directly. This leaves `solve/beat.py` untouched; the library validates the order. Write
> per-order assembly/solve/field seconds from native diagnostics plus H/V cuts. Compare against
> order 4 with the 6M metrics, and compute far-pair-only matrix-entry differences (pairs whose
> centroid distance is > 4× the local edge length). `--dry-run` must not touch the GPU; the
> test covers argument handling and the comparison math on synthetic arrays. No production
> files.

### H-D — `horn-acoustics` (WP-F only, after O-7 and G-R; takes a free writer slot)

> Read plan §13.3. In the isolated research venv the owner approved (never `.venv`), build
> `tools/fdtd/voxelize.py`, `tools/fdtd/run_kwave.py`, `tools/fdtd/far_field.py`,
> `tools/fdtd/README.md` and `tests/test_fdtd_adapters.py`: mirror the quarter mesh, voxelize
> with `trimesh` (≥ 1 solid cell across the wall), a throat velocity plane matched to BEAT's
> ideal piston, CFS-PML, a Kirchhoff box two cells inside the PML recording p and normal
> velocity, and a far field at 10 m on the HornFab cut angles through bempp-cl potential
> operators. Apply a random sub-cell grid offset per run, seeded and recorded. Do not write any
> FDTD update kernel yourself. Engine is k-Wave; if F-2 fails because of wall modelling, one
> PFFDTD-under-WSL2 attempt is allowed, then stop. Report F-1..F-4 with pasted RESULT lines.

## 5. Reporting

After each WP or GPU block, return: WP id; files touched; commands and pasted count/RESULT
lines; gate verdict with the rule applied; `[measured]`/`[inferred]` labels; wall/GPU-h/CPU-h
spent vs cap; next step per §2. One paragraph to the owner at G-V, G-B and G-C, with the table.

## 6. Integrator checklist (each commit, on the owner's go)

Same commit: new `docs/CONTINUITY.md` entry at the top, `docs/ISSUES.md` mirror,
`docs/ACTIVE_STATE.md` if a queue/priority changed, and these index lines:

- `docs/INDEX.md`: "HF18K broadband acceleration — controlling plan:
  `docs/plan/HORNFAB_HF18K_ACCELERATION_PLAN_2026-12-11.md`; orchestrator handoff:
  `docs/handoffs/HORNFAB_HF18K_ORCHESTRATOR_HANDOFF_2026-12-11.md`; research input:
  `docs/plan/HORNFAB_BROADBAND_SOLVER_AND_SEARCH_ARCHITECTURE_RESEARCH_2026-12-11.md`."
- `docs/CODE_MAP.md` (when the modules land): `search/hf_profiles.py`, `search/hf_extension.py`,
  `metrics/hf_report.py`, `tools/hf/hf_band_audit.py`, `tools/hf/lazy_count.py`
  (later `search/home_fitness_hf.py`).

`docs/INDEX.md` was dirty with others' edits at plan time: merge, never overwrite.
