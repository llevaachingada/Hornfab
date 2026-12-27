# Lane A orchestrator — BEM HF audit, rough pass, guards, speed bench

> **Finished, kept as history.** Status checked 2026-12-26: [register](README.md).

2026-12-11 ET · Executes Lane A of
[`HORNFAB_HF_SPEED_TWO_LANE_PLAN_2026-12-11.md`](../plan/HORNFAB_HF_SPEED_TWO_LANE_PLAN_2026-12-11.md)
("the plan"). Thresholds and specs come from
[`HORNFAB_HF18K_ACCELERATION_PLAN_2026-12-11.md`](../plan/HORNFAB_HF18K_ACCELERATION_PLAN_2026-12-11.md)
("HF18K"). You execute; you do not redesign. A real gap → `NOTES_FOR_SENIOR.md` (canonical
checkout, append-only) and stop that line.

**Status 2026-12-13: A10 is executed and closed out.** The gated window ran 18:52-21:24 ET:
finalist + 21-design priority cohort (all material HF failures) + 15/19 dense audit designs,
stopped at a design boundary on the owner's instruction. Receipt, Gate G-B numbers, the exact
resume commands and the GPU/queue handoff are in
[A10_STATUS](../evidence/hf_speed_2026-12-11/laneA/A10_STATUS.md); A7 closeout in
[A7_STATUS](../evidence/hf_speed_2026-12-11/laneA/A7_STATUS.md). What remains of this runbook:
A8/6X (quiet machine), A7.7 bench, Gate R/rough full-band, the four audit designs, and A11.

## 0. Session setup (every session, PowerShell)

```powershell
$C  = "C:\Users\hunte\Hrns\hornlab-search"
$W  = "$C\.claude\worktrees\hf-research"
$PY = "$C\.venv\Scripts\python.exe"
Set-Location $W
$env:PYTHONPATH = $W
$env:OMP_NUM_THREADS="1"; $env:OPENBLAS_NUM_THREADS="1"; $env:MKL_NUM_THREADS="1"; $env:NUMEXPR_NUM_THREADS="1"; $env:VECLIB_MAXIMUM_THREADS="1"
& $PY -c "import hornlab_search; print(hornlab_search.__file__)"   # must print a path under $W
& $PY "$C\tools\night_status.py" --since-hours 24
git -C $W status --porcelain
```

GPU jobs additionally set:

```powershell
$env:HORNLAB_GPU_LOCK = "refuse"
$env:HORNLAB_BEAT_WORKER_DIR = "$C\runs\lanes\gpu\workers"
```

and **every** CLI/tool call passes `--runs-dir "$C\runs" --cache-dir "$C\cache"` (tools:
`--runs-root "$C\runs" --cache-dir "$C\cache"`). Without it the job uses a different lock file
and can collide with a live night. Use `& $PY -m hornlab_search.cli …`, never `hornlab-search.exe`.

## 1. Rules

1. Edit only the files of your WP rows (plan §3). Never touch the canonical checkout, Lane B
   files, `.venv`, `bayes-venv`, the forks, queues, locks or caches (except new cache keys
   written by solves).
2. No git commands except `git status`/`git diff`. The parent integrator commits.
3. Never loosen a threshold or test. Report against HF18K gates exactly.
4. No `gpu-clean` while any night holds the lock; never kill `julia.exe`; one GPU job at a time.
   **Lock path check:** `gpulock` defaults to `<location of the imported hornlab_search>\runs`.
   Every GPU command either passes the canonical runs root (`--runs-dir`/`--runs-root`) or runs
   the canonical code with `PYTHONPATH` cleared. Before the first GPU job of a window, run
   `& $PY -c "from hornlab_search.search import gpulock; print(gpulock._lock_path(r'$C\runs'))"`
   and confirm the printed path is `$C\runs\.gpu.lock`.
5. If `night_status` shows a live GPU holder at a GPU step: do the CPU steps, report
   "waiting for GPU window", stop. Never pause, reorder or edit a night.
6. Paste real bytes (pytest count line, `RESULT` JSON lines) in every receipt; label
   `[measured]`/`[inferred]`; HF results above ~11.6 kHz say "ideal source".

## 2. Sequence

```
A0 (you) ─► A-1: A2 → A1 → (A9 later)      A-2: A3 → A4 → A5
         └► A6 cohorts + E0 (you, CPU, after A3)
GPU window 1 (W-1) ─► A7 ─► A8 (CPU) ─► A9 ─► GPU window 2 ─► A10 ─► A11 report
```

## 3. Your steps

**A0 — environment proof (do first, yourself).** Create `tools/hf/research_env.py`:
- `assert_worktree_import(worktree: Path)`: raise unless `hornlab_search.__file__` is under it.
- `canonical_roots() -> dict(runs, cache)`: the canonical paths above.
- `gpu_job(cmd: str)`: context manager. It refuses unless `HORNLAB_GPU_LOCK == "refuse"`, then
  wraps `hornlab_search.search.gpulock.gpu_lock(cmd, runs_root=<canonical runs>)`.
- `write_provenance(out_dir, cmd, extra)`: JSON with worktree `git rev-parse HEAD`, sha256 of
  `git diff`, `collect_lib_shas()` from the existing code, `sys.executable`, the BLAS env vars,
  argv, and UTC start/end.

Add `tests/test_hf_research_env.py` (monkeypatched paths; the lock is exercised against a temp
runs root, never the canonical one). Run:

```powershell
& $PY -m pytest tests/test_hf_research_env.py -p no:cacheprovider -q
```

**Then dispatch A-1 and A-2 (briefs §4) in parallel.**

**A6 — cohorts and E0 (CPU, after A3 lands).** Build
`research_runs/hf_speed_2026-12-11/laneA/WP0/cohort.json` per HF18K §5.0 (C-M and C-B rules,
read-only run dirs). Then:

```powershell
& $PY tools/hf/hf_band_audit.py --cohort research_runs/hf_speed_2026-12-11/laneA/WP0/cohort.json --profile ext --epw-a 6 --epw-b 6 --dry-run --runs-root "$C\runs" --cache-dir "$C\cache" --out research_runs/hf_speed_2026-12-11/laneA/E0/epw6
& $PY tools/hf/hf_band_audit.py --cohort research_runs/hf_speed_2026-12-11/laneA/WP0/cohort.json --profile ext --epw-a 8 --epw-b 7 --dry-run --runs-root "$C\runs" --cache-dir "$C\cache" --out research_runs/hf_speed_2026-12-11/laneA/E0/epw8_7
& $PY tools/hf/hf_band_audit.py --cohort research_runs/hf_speed_2026-12-11/laneA/WP0/cohort.json --profile ext --epw-a 10 --epw-b 8 --dry-run --runs-root "$C\runs" --cache-dir "$C\cache" --out research_runs/hf_speed_2026-12-11/laneA/E0/epw10_8
& $PY tools/hf/hf_band_audit.py --cohort research_runs/hf_speed_2026-12-11/laneA/WP0/cohort.json --fidelity rough_full --epw-low 4 --epw-a 4 --epw-b 4 --dry-run --runs-root "$C\runs" --cache-dir "$C\cache" --out research_runs/hf_speed_2026-12-11/laneA/E0/rough4
```

Apply rule E0 (HF18K §5.5). Write `E0/E0_TABLE.md`.

**A1 run (CPU, any time after A-1 delivers the tool).**

```powershell
& $PY tools/hf/objective_guards.py --runs-root "$C\runs" --since 2026-12-09 --out research_runs/hf_speed_2026-12-11/laneA/guards
```

Copy the summary table into `docs/evidence/hf_speed_2026-12-11/laneA/GUARDS.md`. List every run
with a dominant term > 40 % of fitness or a scored-term regression > 10 %, with the term names.

**A7 — GPU window 1 (≈ 3 GPU-h; only when the owner says the window is open).** First follow the
`hornlab-gpu-job` skill: confirm the lock is free, record the VRAM baseline, start memwatch with
WDDM shared usage. Then run in order, one job each, from A-2's `research_runs/.../GPU_COMMANDS.md`:

1. `& $PY -m hornlab_search.cli selftest --analytic --runs-dir "$C\runs" --cache-dir "$C\cache"`. Add `--freq-max-hz` only if A-2 had to add it (HF18K 6A).
2. 6M band A: C-M × EPW {3, 4, 6, 8, 10} × {8000, 10079.37, 12699.21}.
3. 6M band B: C-M × EPW {3, 4, 6, 7, 8 (+9 if ≤ 23,000 DOF)} × {14254.38, 17959.39} (+ rear 2.0 arm if rule E0 fired).
4. Rough low band: C-M at `--fidelity rough_full --epw-low 4` and `3`, ≤ 8 kHz only, vs the cached legacy response.
5. O1/O2: M1 band B at the `EPW_B` candidate with `--angle-count 181`, then `--balloon-points 4096`.
6. 6D: `--profile audit --epw-ref <EPW_REF>` on M1, M2, M4.
7. Bench: `& $PY tools/bench/beat_quadrature_bench.py --mesh-dir <A7 band meshes for M1,M2> --orders 1,2,4 --runs-root "$C\runs" --out research_runs/hf_speed_2026-12-11/laneA/bench`.
8. Batching at small N. This tool has no runs-root option and locks `<code location>\runs`, so
   run the **canonical** copy with `PYTHONPATH` cleared:
   `Remove-Item Env:PYTHONPATH; Push-Location $C; & $PY tools\bench\throughput_matrix.py --config <M1 run config.yaml> --mesh <M1 EPW-4 band-B mesh> --freq-sets 12 --batch-sizes 1,4,12 --out "$W\research_runs\hf_speed_2026-12-11\laneA\batch"; Pop-Location; $env:PYTHONPATH = $W`
   (confirm flags with `--help`; never drop a frequency).

Stop rules: spill > 0 MiB → rerun once one EPW lower, then stop that band (S-1); block over
3.75 GPU-h → stop at the next job boundary (S-4). Then compute the G-V rules (HF18K §5.6) and
Gate G-S (HF18K §13.4) from the evidence bytes. Ask the read-only `horn-verifier` to recompute
both independently.

**A8 — cross-solve (CPU, quiet machine, free RAM ≥ 16 GiB, not during Lane B's B3).**
`hf_band_audit.py --backend bempp_cpu` on the three HF18K 6X meshes. Bars per HF18K §5.6 6X.
Abort a single frequency at 90 min wall.

**A9.** Dispatch A-1 to freeze the profiles from the A7 evidence.

**A10 — GPU window 2 (≈ 2 GPU-h).** C-B at the frozen `hf_ext`, then at `rough_full`, then
`--profile audit` on the top 5 by draft `F_hf` plus every material failure. Compute **Gate
G-B** (HF18K §6) and **Gate R** (plan §3) tables. Render top-5 cards with full-band H/V maps
(`hornlab-render` skill).

**A11.** Write `docs/evidence/hf_speed_2026-12-11/laneA/REPORT.md`: one table per gate with
numbers and verdicts, GPU-h/CPU-h spent, measured rough-pass s/candidate (Lane B needs this
number for F-4), and the next owner decisions (O-2/O-3, O-6/O-8). Send its path to Lane B's
orchestrator and the parent.

## 4. Agent briefs

### A-1 (`horn-optimization`)

> Working directory and env: see "Session setup" in
> `docs/handoffs/HF_SPEED_LANE_A_ORCHESTRATOR_2026-12-11.md` (use the canonical `.venv`
> interpreter with `PYTHONPATH` = worktree). Read HF18K §4.2–4.4 and §5.1.
>
> **A2:** create `hornlab_search/search/hf_profiles.py`, `hornlab_search/metrics/hf_report.py`,
> `tests/test_hf_profiles.py` and `tests/test_hf_report.py` exactly as HF18K §5.1 specifies. Add
> one profile family: `rough_full_draft(epw_low, epw_a, epw_b)` (same frequencies as
> `hf18k_ext`, plus the run's legacy ≤ 8 kHz frequencies re-meshed at `epw_low`;
> `balloon_points = 0` because W1 uses cuts only). Fixed interface:
> `hf_report.compute(legacy_resp, hf_resp, profile) -> dict`. Reuse
> `metrics.home_measurement.measure_home` / `measure_plane`; write no beamwidth kernel.
>
> **A1:** create `tools/hf/objective_guards.py` and `tests/test_hf_objective_guards.py`. For each
> run under `--runs-root` started on or after `--since`, read `search.ndjson` and the per-row
> terms. Compute per generation:
> - the share of each fitness term in the fitness (`home_w1_v1`: A1 worst/sym parts, LOAD/3,
>   MISS, size; v11 J: its stored terms);
> - `dominant_term` = any term > 40 % of the generation-best fitness;
> - `scored_regression` = any term worse by > 10 % between the first and last populated
>   generation's best row;
> - `held_out_drift` = change in W1 per-plane mean angle, per-plane RMS, `fit_load_min_re_z`
>   and size between those rows.
>
> Skip empty generations explicitly (HELIOS's vacuous-pass bug). Output JSON plus a Markdown
> table. Tests use synthetic `search.ndjson` fixtures, including one dominated and one
> vacuous case.
>
> **A9 (only when dispatched):** write literal `hf18k_ext_v1`, `hf18k_audit_v1` and (if Gate R
> passed) `rough_full_v1` constants from the evidence file named in the dispatch; pin them in
> tests.
>
> Run:
> `& $PY -m pytest tests/test_hf_profiles.py tests/test_hf_report.py tests/test_hf_objective_guards.py tests/test_home_fitness.py tests/test_home_fitness_support.py -p no:cacheprovider -q`
> Return: files, the pytest count line, open issues.

### A-2 (`horn-acoustics`)

> Working directory and env: as A-1. Read HF18K §4.2, §4.5, §5.2, §5.3, §13.2, §13.4.
>
> **A3:** create `hornlab_search/search/hf_extension.py`, `tools/hf/__init__.py`,
> `tools/hf/hf_band_audit.py`, `tests/test_hf_extension.py` and
> `tests/test_tools_hf_band_audit.py` per HF18K §5.2. Add:
> - `--fidelity {ext,audit,rough_full}`, `--epw-low`;
> - `--runs-root` and `--cache-dir` (default: `tools/hf/research_env.canonical_roots()`);
> - `--backend {beat_cuda,bempp_cpu}`.
>
> Every non-dry-run GPU solve goes through `research_env.gpu_job()` and writes provenance.
> Band specs come from `dataclasses.replace(config.mesh_spec(mode, cfg), epw=…, f_max_hz=…)`
> and `dataclasses.replace(config.solve_spec(mode, cfg), freqs_hz=…)`. Mirror the cache
> lookup/store pattern of `search/evaluate.py::_compute_band_split` (~1337–1440) and the design
> reconstruction of `cli.py::_verify_body` (~1052). Edit neither. Fake-backend tests are modelled
> on `tests/test_search_band_seam.py`.
>
> **A4:** add `--f-max-hz` to `tools/analysis/mesh_policy_ab.py` and `mesh_acoustic_ab.py`
> (default None = byte-identical). Extend `tests/test_mesh_policy_ab.py` and add
> `tests/test_mesh_acoustic_ab_fmax.py`.
>
> **A5:** create `tools/bench/beat_quadrature_bench.py` and
> `tests/test_bench_beat_quadrature.py` per HF18K §13.4. The `SolveConfig` comes from
> `hornlab_search.solve.beat.BeatBackend.make_config(mesh, spec)`; only `quadrature_order` is
> replaced; the library is called directly. Add a far-pair entry-error estimate (pairs with
> centroid distance > 4× local edge). `--dry-run` must not touch the GPU.
>
> Finally write `research_runs/hf_speed_2026-12-11/laneA/GPU_COMMANDS.md` with the exact A7/A10
> command lines from your tools' `--help`.
>
> Run:
> `& $PY -m pytest tests/test_hf_extension.py tests/test_tools_hf_band_audit.py tests/test_mesh_policy_ab.py tests/test_mesh_acoustic_ab_fmax.py tests/test_bench_beat_quadrature.py tests/test_search_band_seam.py tests/test_search_evaluate.py tests/test_solve_cache_namespace.py -p no:cacheprovider -q`
> Return: files, the pytest count line, open issues.

### Read-only `horn-verifier` (on demand)

> Review A-1/A-2 diffs before A6 (frequency lists, band tops, EPW, quadrants, seam frequency on
> the right mesh, statuses never silently zero, lock path always canonical). After A7 and A10,
> recompute every gate table from the evidence bytes and state pass/fail per rule. Never change
> a threshold.

## 5. Receipts to the parent

Per WP: id, files, commands with pasted count/`RESULT` lines, gate verdicts with the rule
applied, GPU-h/CPU-h vs cap, next step. At A11: the report path plus a 5-line summary.
